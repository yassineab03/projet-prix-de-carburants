"""Transformateur d'imputation explicite, sans dépendance aux DLL de NMF/KNN."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.utils.validation import check_is_fitted


class TabularImputer(TransformerMixin, BaseEstimator):
    """Médiane apprise sur train ou constante ; conserve les colonnes vides.

    Si une colonne numérique est entièrement manquante à l'apprentissage,
    sa valeur de repli est 0. Un indicateur rend son absence explicite.
    Les indicateurs suivent les colonnes manquantes à l'apprentissage seulement.
    """
    def __init__(self, strategy='median', fill_value='Inconnu', add_indicator=False,
                 keep_empty_features=True):
        self.strategy = strategy
        self.fill_value = fill_value
        self.add_indicator = add_indicator
        self.keep_empty_features = keep_empty_features

    def fit(self, X, y=None):
        values = np.asarray(X)
        self.n_features_in_ = values.shape[1]
        self.feature_names_in_ = np.asarray(getattr(X, 'columns', [f'x{i}' for i in range(values.shape[1])]), dtype=object)
        missing = pd.isna(values)
        self.indicator_columns_ = np.flatnonzero(missing.any(axis=0)) if self.add_indicator else np.array([], dtype=int)
        if self.strategy == 'median':
            numeric = values.astype(float)
            self.statistics_ = np.array([np.median(c[~np.isnan(c)]) if (~np.isnan(c)).any() else 0.
                                         for c in numeric.T])
        elif self.strategy == 'constant':
            self.statistics_ = np.full(values.shape[1], self.fill_value, dtype=object)
        else:
            raise ValueError('Stratégie inconnue')
        return self

    def transform(self, X):
        check_is_fitted(self, 'statistics_')
        values = np.asarray(X, dtype=float if self.strategy == 'median' else object).copy()
        if values.shape[1] != self.n_features_in_:
            raise ValueError('Nombre de colonnes différent de celui de fit')
        missing = pd.isna(values)
        for j, fill in enumerate(self.statistics_):
            values[missing[:, j], j] = fill
        if len(self.indicator_columns_):
            values = np.column_stack([values, missing[:, self.indicator_columns_].astype(float)])
        return values

    def get_feature_names_out(self, input_features=None):
        check_is_fitted(self, 'statistics_')
        names = self.feature_names_in_ if input_features is None else np.asarray(input_features, dtype=object)
        extra = np.array([f'missing_{names[j]}' for j in self.indicator_columns_], dtype=object)
        return np.concatenate([names, extra])
