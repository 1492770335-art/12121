# Fit with the native R packages and the settings archived in V8.
suppressPackageStartupMessages(library(survival))
options(warn = 1, rf.cores = 1L)
argv <- commandArgs(trailingOnly = TRUE)
method <- argv[[1]]
train <- read.csv(argv[[2]], check.names = FALSE)
test <- read.csv(argv[[3]], check.names = FALSE)
set.seed(as.integer(argv[[5]]))
validate <- argv[[6]] == "1"
if (method %in% c("DTR", "ITR")) dyn.load(Sys.getenv("M1_SCORE_SO"))
cat("Starting", method, "n", nrow(train), "test", nrow(test), "\n")

mean_forest_scores <- function(forest, data) {
    if (any(forest@nCat != 0)) stop("Expected numeric predictors")
    trees <- lapply(forest@trees, function(tree) list(tree$nodes, tree$mean))
    .Call("forest_scores", trees, as.double(data$Z1), as.double(data$Z2))
}

predict_scores <- function(step, test) {
    strat <- step@survRF@strat
    if (length(strat) != 2 || !identical(as.numeric(step@txLevels), c(0, 1))) {
        stop("Unexpected treatment levels in native stratified forest")
    }
    vapply(strat, mean_forest_scores, numeric(nrow(test)), data=test)
}

use_itr_mean_prediction <- function() {
    pkg <- asNamespace("itrSurv")
    predict_original <- get(".Predict", pkg)
    criterion <- get(".CriticalValueCriterion", pkg)
    time_count <- get(".NTimes", pkg)
    empty_curves <- NULL
    # The archived mean-only package omits per-tree curves. Its R predictor
    # still allocates a zero time-by-subject matrix for each tree and scans
    # every subject at every node. Preserve the single zero matrix used for
    # training summaries and traverse the same stored trees for the means.
    predict_mean <- function(object, newdata, ..., params) {
        if (!is(object, "SurvRF") || !is.data.frame(newdata) ||
            !identical(names(newdata), c("Z1", "Z2")) ||
            !all(vapply(newdata, is.numeric, logical(1))) ||
            !is.null(object@trees[[1L]]$Func) || criterion(params) != "mean") {
            return(predict_original(object, newdata, ..., params=params))
        }
        dims <- as.integer(c(time_count(params), nrow(newdata)))
        if (!identical(dim(empty_curves), dims)) {
            empty_curves <<- matrix(0, nrow=dims[1L], ncol=dims[2L])
        }
        list(Func=empty_curves, mean=mean_forest_scores(object, newdata))
    }
    assignInNamespace(".Predict", predict_mean, ns="itrSurv")
}

pick <- function(s, tie, tie_function, maximize = TRUE) {
    answer <- 1L + as.integer(if (maximize) s[, 2] > s[, 1] else s[, 2] < s[, 1])
    tied <- if (maximize) {
        which(pmin(s[, 1], s[, 2]) >= pmax(s[, 1], s[, 2]) - 1e-8)
    } else {
        which(pmax(s[, 1], s[, 2]) <= pmin(s[, 1], s[, 2]) + 1e-8)
    }
    for (i in tied) answer[i] <- tie_function(s[i, ], tie)
    answer
}

extract_action <- function(x, n) {
    if (is.list(x) && !is.null(x$optimal)) x <- x$optimal
    if (isS4(x)) x <- slot(x, "optimalTx")
    x <- as.numeric(x)
    stopifnot(length(x) == n, all(x %in% 0:1))
    as.integer(x)
}


predict_cif <- function(fit, test) {
    native <- fit$forest$nativeArray
    stopifnot(identical(fit$xvar.names, c("Z1", "Z2")),
              all(native$parmID %in% 0:2), all(native$mwcpSZ == 0))
    cut <- sort(unique(native$contPT[native$parmID == 1]))
    stopifnot(all(is.finite(cut)))
    # Every tree is constant within each occupied interval / Z2 pair.
    cell <- findInterval(test$Z1, cut, left.open=TRUE) + (length(cut) + 1L) * test$Z2
    representatives <- which(!duplicated(cell))
    in_cell <- match(cell, cell[representatives])
    cif <- numeric(length(representatives))
    for (i in seq(1L, length(representatives), by=5000L)) {
        rows <- i:min(length(representatives), i + 4999L)
        pred <- predict(fit, newdata=test[representatives[rows], c("Z1","Z2"), drop=FALSE])
        stopifnot(length(dim(pred$cif)) == 3L, dim(pred$cif)[3] == 2L)
        k <- max(which(pred$time.interest <= 3))
        stopifnot(is.finite(k))
        cif[rows] <- pred$cif[, k, 1]
    }
    result <- cif[in_cell]
    if (validate) {
        pred <- predict(fit, newdata=test[, c("Z1","Z2"), drop=FALSE])
        k <- max(which(pred$time.interest <= 3))
        stopifnot(identical(result, unname(pred$cif[, k, 1])))
        cat("Exact native CIF parity\n")
    }
    result
}

if (method == "DTR") {
    suppressPackageStartupMessages(library(dtrSurv))
    print(packageVersion("dtrSurv"))
    fit <- dtrSurv::dtrSurv(data=train, txName="Trt",
        models=list(Surv(obs_time,D.0)~Z1+Z2),
        usePrevTime=TRUE, tau=3, timePoints="uni", nTimes=100,
        criticalValue="mean", splitRule="mean", ERT=TRUE, uniformSplit=TRUE,
        replace=FALSE, randomSplit=.2, nTree=300, mTry=1,
        pooled=FALSE, stratifiedSplit=.1, nodeSize=5, minEvent=2)
    step <- fit@stageResults[[1]]
    s <- predict_scores(step, test)
    tie <- fit@params@tieMethod
    tie_fun <- getFromNamespace(".whichMax", "dtrSurv")
    initial_rng <- .Random.seed
    results <- pick(s, tie, tie_fun) - 1L
    if (validate) {
        .Random.seed <- initial_rng
        p <- predict(fit, newdata=test, stage=1, findOptimal=TRUE)
        stopifnot(identical(results, extract_action(p, nrow(test))))
        cat("Exact native action parity\n")
    }
} else if (method == "ITR") {
    suppressPackageStartupMessages(library(dplyr))
    suppressPackageStartupMessages(library(itrSurv))
    print(packageVersion("itrSurv"))
    if (!validate) use_itr_mean_prediction()
    times <- sort(unique(train$obs_time[train$D.0 == 1]))
    fit <- itrSurv::itrSurv(
        data=train[order(train$obs_time), ], endPoint="CR",
        yName="obs_time", txName="Trt", epName="status",
        models=list(Surv(obs_time,D.0)~Z1+Z2,Surv(obs_time,D.1)~Z1+Z2),
        timePointsSurvival=times, timePointsEndpoint=times, tau=3,
        criticalValue1="mean", criticalValue2="mean", tol1=c(.07,0),
        splitRule1="mean_surv", splitRule2="gray_cr",
        ERT=TRUE, uniformSplit=TRUE, replace=FALSE, randomSplit=.2,
        nTree=300, mTry=1, pooled=FALSE, stratifiedSplit=.1,
        nodeSizeSurv=5, nodeSizeEnd=5, minEventSurv=2, minEventEnd=2)
    surv <- predict_scores(fit@phaseResults[[1]], test)
    cif <- predict_scores(fit@phaseResults[[2]], test)
    tie_fun <- getFromNamespace(".whichExtremum", "itrSurv")
    initial_rng <- .Random.seed
    a1 <- pick(surv, fit@params@survivalparam@tieMethod, tie_fun)
    gate <- rowSums(surv >= (1 - .07) * surv[cbind(seq_len(nrow(test)), a1)]) == 1
    a2 <- pick(cif, fit@params@endpointparam@tieMethod,
               function(s, tie) tie_fun(s, tie, findMax=FALSE), maximize=FALSE)
    results <- ifelse(gate, a1, a2) - 1L
    if (validate) {
        .Random.seed <- initial_rng
        p1 <- predict(fit, newdata=test, Phase=1, endPoint="CR", epName1="status", findOptimal=TRUE)
        p2 <- predict(fit, newdata=test, Phase=2, endPoint="CR", epName1="status", findOptimal=TRUE)
        native <- ifelse(p1$optimal@Ratio_Stopping_Ind == 1,
                         extract_action(p1, nrow(test)), extract_action(p2, nrow(test)))
        stopifnot(identical(as.integer(results), as.integer(native)))
        cat("Exact native action parity\n")
    }
} else if (method == "RSF") {
    suppressPackageStartupMessages(library(randomForestSRC))
    print(packageVersion("randomForestSRC"))
    dcf <- matrix(NA_real_, nrow(test), 2)
    for (a in 0:1) {
        sub <- train[train$Trt == a, , drop=FALSE]
        sub$status <- as.integer(sub$status)
        fit <- randomForestSRC::rfsrc(Surv(obs_time,status)~Z1+Z2,
            data=sub, ntree=500, nodesize=15, mtry=2, nsplit=10,
            splitrule="logrankCR", cause=1, importance=FALSE, block.size=1)
        dcf[, a + 1L] <- predict_cif(fit, test)
    }
    stopifnot(all(is.finite(dcf)))
    results <- as.integer(dcf[, 2] < dcf[, 1] - 1e-12)
} else {
    stop("Unknown method")
}
stopifnot(length(results) == nrow(test), all(results %in% 0:1))
writeLines(as.character(results), argv[[4]])
cat("Done", method, "\n")
