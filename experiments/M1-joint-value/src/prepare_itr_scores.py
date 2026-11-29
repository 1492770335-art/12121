"""Drop unused per-tree curves from the pinned itrSurv build for mean-only prediction.

Growing the forest, training-sample aggregated curves, stopping, and node
means are unaffected. Use the full package for native predict parity checks.
"""
import argparse
from pathlib import Path


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Pinned itrSurv source mismatch: {old!r}")
    return text.replace(old, new)


def prepare(package):
    f_path = package / "src" / "itrSurv.f90"
    r_path = package / "R" / "survRF.R"
    f = f_path.read_text()
    f = replace_once(f, "    trees(iTree)%Func = Func(:,1:ncur)\n", "")
    f = replace_once(f, "  REAL(dp), DIMENSION(1:nt*nr), INTENT(OUT) :: Func\n",
                     "  REAL(dp), DIMENSION(1:1), INTENT(OUT) :: Func\n")
    f = replace_once(f, """  j = 0
  DO i = 1, SIZE(trees(iTree)%Func,2)
    Func(j+1:j+SIZE(trees(iTree)%Func,1)) = trees(iTree)%Func(:,i)
    j = j + SIZE(trees(iTree)%Func,1)
  END DO""", "  Func(1) = 0.d0")
    r = r_path.read_text()
    r = replace_once(r, "Func = as.double(x = numeric(length = treeDims$nr*nTimes)),", "Func = 0.0,")
    r = replace_once(r, """    trees[[ i ]]$Func <- matrix(data = temp$Func,
                                    nrow = nTimes,
                                    ncol = treeDims$nr)
""", "")
    f_path.write_text(f)
    r_path.write_text(r)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    prepare(parser.parse_args().package)
