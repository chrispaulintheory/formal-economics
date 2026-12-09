"""Empirical data catalog, fetcher, and leak-free preparation pipeline."""
from .catalog import COUNTRIES, MEASUREMENT_ONTOLOGY, US_FRED_SPECS, catalog_as_dicts
from .fetch import fetch_all
from .prepare import prepare_all
