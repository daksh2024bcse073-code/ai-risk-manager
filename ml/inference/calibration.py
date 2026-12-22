"""Map class-weighted model scores to validation-calibrated estimates."""
import numpy as np
from scipy.special import expit, logit
from sklearn.linear_model import LogisticRegression


def _log_odds(scores):
    return logit(np.clip(np.asarray(scores, dtype=float), 1e-7, 1 - 1e-7))


def fit_calibration(scores, labels):
    fit = LogisticRegression(C=1e6).fit(_log_odds(scores).reshape(-1, 1), labels)
    if fit.coef_[0, 0] <= 0:
        raise ValueError("Calibration must preserve score ordering")
    return {"slope": float(fit.coef_[0, 0]), "offset": float(fit.intercept_[0])}


def calibrate(scores, params):
    return expit(params["slope"] * _log_odds(scores) + params["offset"])
