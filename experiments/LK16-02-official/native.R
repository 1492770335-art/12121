# The native packages receive only the fold's design matrix and training response.
suppressPackageStartupMessages(library(survival))
options(warn = 1L, rf.cores = 1L)
argv <- commandArgs(trailingOnly = TRUE)
method <- argv[[1L]]
set.seed(as.integer(argv[[2L]]))
input <- read.csv(file("stdin"), check.names = FALSE)
features <- grep("^z[[:digit:]]+$", names(input), value = TRUE)
stopifnot(length(features) > 0L, all(input$role %in% c(0L, 1L)))
train <- input[input$role == 0L, c("obs_time", "status", "Trt", "D.0", "D.1", features),
               drop = FALSE]
test <- input[input$role == 1L, features, drop = FALSE]
stopifnot(nrow(train) > 0L, nrow(test) > 0L, setequal(train$Trt, 0:1),
          setequal(train$status[train$status > 0L], 1:2))
tau <- 36
grid <- seq(0, tau, length.out = 101L)
mtry <- min(2L, length(features))
surv_formula <- reformulate(features, response = "Surv(obs_time,D.0)")
nrm_formula <- reformulate(features, response = "Surv(obs_time,D.1)")

decode_action <- function(pred) {
    if (is.list(pred) && !is.null(pred$optimal)) pred <- pred$optimal
    if (isS4(pred)) pred <- slot(pred, "optimalTx")
    action <- as.character(pred)
    if (length(action) != nrow(test) || anyNA(action) || !all(action %in% c("0", "1"))) {
        stop("invalid native treatment labels")
    }
    as.integer(action)
}

fit_dtr <- function() {
    suppressPackageStartupMessages(library(dtrSurv))
    fit <- dtrSurv::dtrSurv(data = train, txName = "Trt",
        models = list(surv_formula), usePrevTime = TRUE,
        tau = tau, timePoints = "uni", nTimes = 100L,
        criticalValue = "mean", splitRule = "mean", ERT = TRUE,
        uniformSplit = TRUE, replace = FALSE, randomSplit = .2,
        nTree = 300L, mTry = mtry, pooled = FALSE, stratifiedSplit = .1,
        nodeSize = 5L, minEvent = 2L)
    stopifnot(setequal(as.character(fit@stageResults[[1L]]@txLevels), c("0", "1")))
    decode_action(predict(fit, newdata = test, stage = 1L, findOptimal = TRUE))
}

fit_itr <- function() {
    suppressPackageStartupMessages(library(dplyr))
    suppressPackageStartupMessages(library(itrSurv))
    fit <- itrSurv::itrSurv(data = train[order(train$obs_time), ], endPoint = "CR",
        yName = "obs_time", txName = "Trt", epName = "status",
        models = list(surv_formula, nrm_formula),
        timePointsSurvival = grid, timePointsEndpoint = grid, tau = tau,
        criticalValue1 = "mean", criticalValue2 = "mean", tol1 = c(.10, 0),
        splitRule1 = "mean_surv", splitRule2 = "gray_cr", ERT = TRUE,
        uniformSplit = TRUE, replace = FALSE, randomSplit = .2,
        nTree = 300L, mTry = mtry, pooled = FALSE, stratifiedSplit = .1,
        nodeSizeSurv = 5L, nodeSizeEnd = 5L, minEventSurv = 2L, minEventEnd = 2L)
    stopifnot(setequal(as.character(fit@phaseResults[[1L]]@txLevels), c("0", "1")))
    phase1 <- predict(fit, newdata = test, Phase = 1L, endPoint = "CR",
                      epName1 = "status", findOptimal = TRUE)
    phase2 <- predict(fit, newdata = test, Phase = 2L, endPoint = "CR",
                      epName1 = "status", findOptimal = TRUE)
    d1 <- decode_action(phase1)
    d2 <- decode_action(phase2)
    stop_at_phase1 <- as.integer(as.character(phase1$optimal@Ratio_Stopping_Ind))
    if (length(stop_at_phase1) != nrow(test) || anyNA(stop_at_phase1) || !all(stop_at_phase1 %in% 0:1)) {
        stop("invalid native stopping indicator")
    }
    ifelse(stop_at_phase1 == 1L, d1, d2)
}

fit_rsf <- function() {
    suppressPackageStartupMessages(library(randomForestSRC))
    response <- reformulate(c("Trt", features), response = "Surv(obs_time,status)")
    fit <- randomForestSRC::rfsrc(response, data = train, ntree = 500L,
        nodesize = 15L, mtry = min(2L, length(features) + 1L),
        nsplit = 10L, splitrule = "logrankCR", cause = 1L,
        ntime = grid, importance = FALSE, block.size = 1L)
    risks <- lapply(0:1, function(a) {
        newdata <- test
        newdata$Trt <- a
        pred <- predict(fit, newdata = newdata)
        dims <- dim(pred$cif)
        if (length(dims) != 3L || dims[1L] != nrow(test) || dims[3L] != 2L) {
            stop("invalid CIF dimensions")
        }
        at <- which(pred$time.interest <= tau)
        if (!length(at)) return(rep(0, nrow(test)))
        pred$cif[, max(at), 1L]
    })
    if (!all(is.finite(risks[[1L]])) || !all(is.finite(risks[[2L]]))) {
        stop("invalid CIF risk")
    }
    as.integer(risks[[2L]] < risks[[1L]] - 1e-12)
}

error_class <- function(e) {
    message <- conditionMessage(e)
    keys <- c("treatment label|stopping indicator", "CIF dimension|CIF risk",
              "NA/NaN/Inf|missing value", "subscript|out of bound",
              "there is no package|not find function|namespace", "timePoint|nTimes|tau",
              "unused argument|formal argument", "allocation|memory", "treatment|one level")
    values <- c("treatment_encoding", "cif_shape", "missing_value", "index_error",
                "missing_package", "time_grid", "api_arguments", "memory", "treatment_design")
    match <- which(vapply(keys, function(p) grepl(p, message, ignore.case = TRUE), logical(1)))
    if (length(match)) values[[match[[1L]]]] else "native_fit_error"
}

answer <- tryCatch(switch(method, ITR = fit_itr(), DTR = fit_dtr(), RSF = fit_rsf(),
                          stop("unknown method")), error = function(e) {
    cat("\nLK16_FAIL|", method, "|", error_class(e), "\n", sep = "")
    NULL
})
if (is.null(answer)) quit(save = "no", status = 1L)
stopifnot(length(answer) == nrow(test), all(answer %in% 0:1))
cat("\nLK16_OK|", method, "|", paste0(answer, collapse = ""), "\n", sep = "")
