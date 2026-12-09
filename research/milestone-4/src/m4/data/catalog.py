"""Data catalog, institutional metadata, and measurement ontology for Milestone 4.

Every ingested series carries full provenance metadata required by Milestone 4 §3 & §5:
source, series_id, definition, units, frequency, seasonal_adjustment, publication_lag_q,
revision_history, vintage_availability, transformation, institutional_comparability,
and known_limitations.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List


@dataclass(frozen=True)
class CountryMeta:
    code: str
    name: str
    currency_regime: str  # "sovereign_fiat" | "monetary_union"
    central_bank: str
    inflation_target_pct: float
    institutional_notes: str


COUNTRIES: Dict[str, CountryMeta] = {
    "US": CountryMeta(
        code="US",
        name="United States",
        currency_regime="sovereign_fiat",
        central_bank="Federal Reserve",
        inflation_target_pct=2.0,
        institutional_notes="Sovereign national currency issuer (USD); reserve currency; full ALFRED real-time vintages and SPF professional forecasts available.",
    ),
    "GBR": CountryMeta(
        code="GBR",
        name="United Kingdom",
        currency_regime="sovereign_fiat",
        central_bank="Bank of England",
        inflation_target_pct=2.0,
        institutional_notes="Sovereign national currency issuer (GBP); high energy/import exposure; Brexit structural shift post-2016/2020.",
    ),
    "EA": CountryMeta(
        code="EA",
        name="Euro Area",
        currency_regime="monetary_union",
        central_bank="European Central Bank",
        inflation_target_pct=2.0,
        institutional_notes=(
            "MONETARY UNION (EUR, est. 1999): member states do NOT individually issue the currency "
            "they borrow in; fiscal policy is decentralized across national treasuries under EU fiscal rules. "
            "Explicitly NOT institutionally equivalent to sovereign national currency issuers."
        ),
    ),
    "CAN": CountryMeta(
        code="CAN",
        name="Canada",
        currency_regime="sovereign_fiat",
        central_bank="Bank of Canada",
        inflation_target_pct=2.0,
        institutional_notes="Sovereign national currency issuer (CAD); commodity exporter closely integrated with US business cycle.",
    ),
    "AUS": CountryMeta(
        code="AUS",
        name="Australia",
        currency_regime="sovereign_fiat",
        central_bank="Reserve Bank of Australia",
        inflation_target_pct=2.5,
        institutional_notes="Sovereign national currency issuer (AUD); commodity exporter; RBA target band 2-3% (midpoint 2.5%).",
    ),
    "JPN": CountryMeta(
        code="JPN",
        name="Japan",
        currency_regime="sovereign_fiat",
        central_bank="Bank of Japan",
        inflation_target_pct=2.0,
        institutional_notes=(
            "Sovereign national currency issuer (JPY); prolonged zero/negative interest-rate bound (ZLB) "
            "and yield curve control (2016-2024); public debt >200% of GDP with historically low inflation until 2022."
        ),
    ),
}


@dataclass(frozen=True)
class SeriesSpec:
    role: str
    country: str
    source: str
    series_id: str
    definition: str
    units: str
    frequency: str
    seasonal_adjustment: str
    publication_lag_q: int
    revision_history: str
    vintage_availability: str
    transformation: str
    institutional_comparability: str
    known_limitations: str


US_FRED_SPECS: List[SeriesSpec] = [
    SeriesSpec(
        role="cpi", country="US", source="FRED (BLS)", series_id="CPIAUCSL",
        definition="Consumer Price Index for All Urban Consumers: All Items in U.S. City Average",
        units="Index 1982-1984=100", frequency="monthly", seasonal_adjustment="SA",
        publication_lag_q=0, revision_history="Annual seasonal-factor revisions only",
        vintage_availability="ALFRED real-time vintages (CPIAUCNS unrevised NSA companion)",
        transformation="Quarterly average -> annualized q/q log change 400*ln(P_t/P_{t-1})",
        institutional_comparability="US CPI uses owners' equivalent rent (OER, ~26% weight); differs from Euro Area HICP (excludes OER).",
        known_limitations="Seasonal adjustment factors revised annually; shelter lags market rents by 12-18 months.",
    ),
    SeriesSpec(
        role="cpi_nsa", country="US", source="FRED/ALFRED (BLS)", series_id="CPIAUCNS",
        definition="Consumer Price Index for All Urban Consumers: All Items (Not Seasonally Adjusted)",
        units="Index 1982-1984=100", frequency="monthly", seasonal_adjustment="NSA",
        publication_lag_q=0, revision_history="Essentially unrevised after first release",
        vintage_availability="Full ALFRED real-time vintages downloaded",
        transformation="Quarterly average -> 4Q YoY and annualized q/q",
        institutional_comparability="Directly comparable to NSA national CPIs in BIS WS_LONG_CPI.",
        known_limitations="Contains seasonal fluctuations in q/q changes; used for real-time vintage verification.",
    ),
    SeriesSpec(
        role="core_cpi", country="US", source="FRED (BLS)", series_id="CPILFESL",
        definition="Consumer Price Index: All Items Less Food and Energy",
        units="Index 1982-1984=100", frequency="monthly", seasonal_adjustment="SA",
        publication_lag_q=0, revision_history="Annual seasonal-factor revisions",
        vintage_availability="ALFRED available",
        transformation="Quarterly average -> annualized q/q log change",
        institutional_comparability="Alternative underlying-inflation measurement (excludes volatile energy/food).",
        known_limitations="Heavy shelter weight (~42% of core CPI).",
    ),
    SeriesSpec(
        role="pce", country="US", source="FRED/ALFRED (BEA)", series_id="PCEPI",
        definition="Personal Consumption Expenditures: Chain-type Price Index",
        units="Index 2017=100", frequency="monthly", seasonal_adjustment="SA",
        publication_lag_q=0, revision_history="Monthly, annual, and comprehensive NIPA benchmark revisions",
        vintage_availability="Full ALFRED real-time vintages downloaded",
        transformation="Quarterly average -> annualized q/q log change",
        institutional_comparability="Federal Reserve's preferred inflation gauge; chain-weighted (captures substitution).",
        known_limitations="Subject to non-trivial NIPA revisions (verified +0.2-0.4 pp in M3).",
    ),
    SeriesSpec(
        role="core_pce", country="US", source="FRED/ALFRED (BEA)", series_id="PCEPILFE",
        definition="Personal Consumption Expenditures Excluding Food and Energy (Chain-Type Price Index)",
        units="Index 2017=100", frequency="monthly", seasonal_adjustment="SA",
        publication_lag_q=0, revision_history="Monthly, annual, and benchmark NIPA revisions",
        vintage_availability="Full ALFRED real-time vintages downloaded",
        transformation="Quarterly average -> annualized q/q log change",
        institutional_comparability="Fed core policy target; lower housing weight than Core CPI.",
        known_limitations="Revised retrospectively; contains imputed non-market financial services.",
    ),
    SeriesSpec(
        role="gdp_deflator", country="US", source="FRED (BEA)", series_id="GDPDEF",
        definition="Gross Domestic Product: Implicit Price Deflator",
        units="Index 2017=100", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="Advance, second, third estimates + annual/benchmark NIPA revisions",
        vintage_availability="ALFRED available",
        transformation="Annualized q/q log change 400*ln(P_t/P_{t-1})",
        institutional_comparability="Domestic production price index; excludes direct import prices; links Real and Nominal GDP exactly.",
        known_limitations="1-quarter release lag for advance estimate; subject to NIPA revisions.",
    ),
    SeriesSpec(
        role="real_gdp", country="US", source="FRED/ALFRED (BEA)", series_id="GDPC1",
        definition="Real Gross Domestic Product",
        units="Billions of Chained 2017 Dollars (SAAR)", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="Substantial NIPA revisions across advance/second/third and annual benchmarks",
        vintage_availability="Full ALFRED real-time vintages downloaded",
        transformation="Annualized q/q log growth 400*ln(Y_t/Y_{t-1}); one-sided Hamilton (2018) output gap",
        institutional_comparability="Standard SNA 2008 chained volume measure.",
        known_limitations="COVID-19 Q2-Q3 2020 extreme swing (+30%/-30% annualized) requires robust handling in gap filters.",
    ),
    SeriesSpec(
        role="nom_gdp", country="US", source="FRED (BEA)", series_id="GDP",
        definition="Gross Domestic Product (Nominal)",
        units="Billions of Dollars (SAAR)", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="NIPA revisions",
        vintage_availability="ALFRED available",
        transformation="Denominator for fiscal ratios; verified GDP ≈ GDPC1 * GDPDEF / 100",
        institutional_comparability="Denominator for GDP ratios across accounting identities.",
        known_limitations="1-quarter release lag.",
    ),
    SeriesSpec(
        role="unrate", country="US", source="FRED/ALFRED (BLS)", series_id="UNRATE",
        definition="Unemployment Rate (Civilian, 16 years and over)",
        units="Percent", frequency="monthly", seasonal_adjustment="SA",
        publication_lag_q=0, revision_history="Minor annual seasonal revisions",
        vintage_availability="Full ALFRED real-time vintages downloaded",
        transformation="Quarterly average; one-sided expanding/rolling slack gap -(u_t - u*_t|t)",
        institutional_comparability="Harmonized ILO definition; directly comparable to OECD harmonized unemployment across all 6 economies.",
        known_limitations="Does not capture labor-force participation shifts or hours worked; 2020Q2 pandemic furlough spike.",
    ),
    SeriesSpec(
        role="cap_util", country="US", source="FRED (Board of Governors)", series_id="TCU",
        definition="Capacity Utilization: Total Index (Manufacturing, Mining, Electric & Gas Utilities)",
        units="Percent of Capacity", frequency="monthly", seasonal_adjustment="SA",
        publication_lag_q=0, revision_history="Annual industrial production benchmark revisions",
        vintage_availability="ALFRED available",
        transformation="Quarterly average; one-sided deviation from expanding historical mean",
        institutional_comparability="Direct observable physical capacity measure (alternative to estimated potential GDP); US-specific in this dataset.",
        known_limitations="Covers industrial sector (~18% of US GDP), not services.",
    ),
    SeriesSpec(
        role="wage_ulc", country="US", source="FRED (BLS)", series_id="ULCNFB",
        definition="Nonfarm Business Sector: Unit Labor Costs for All Workers",
        units="Index 2017=100", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="Revised with productivity and NIPA compensation releases",
        vintage_availability="ALFRED available",
        transformation="Annualized q/q log change",
        institutional_comparability="Productivity-adjusted nominal labor cost; directly measures cost-push pressure.",
        known_limitations="Noisy quarterly productivity swings; revised with NIPA.",
    ),
    SeriesSpec(
        role="wage_ahe", country="US", source="FRED (BLS)", series_id="AHETPI",
        definition="Average Hourly Earnings of Production and Nonsupervisory Employees, Total Private",
        units="Dollars per Hour", frequency="monthly", seasonal_adjustment="SA",
        publication_lag_q=0, revision_history="Annual CES benchmark revisions",
        vintage_availability="ALFRED available",
        transformation="Quarterly average -> annualized q/q log change",
        institutional_comparability="Long-history nominal wage growth proxy; comparable to OECD hourly earnings.",
        known_limitations="Composition effects (e.g. 2020Q2 low-wage job losses artificially spiked average hourly earnings).",
    ),
    SeriesSpec(
        role="labor_share", country="US", source="FRED (BLS)", series_id="PRS85006173",
        definition="Nonfarm Business Sector: Labor Share for All Workers",
        units="Index 2017=100", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="Revised with NIPA income accounts",
        vintage_availability="ALFRED available",
        transformation="Log deviation from strictly one-sided expanding mean (distributional wage-share gap)",
        institutional_comparability="Direct empirical proxy for conflict-inflation wage share omega_t; US-specific.",
        known_limitations="Index form (2017=100) rather than raw level; captures secular downward trend requiring one-sided detrending.",
    ),
    SeriesSpec(
        role="oil_brent", country="US", source="FRED (EIA)", series_id="MCOILBRENTEU",
        definition="Crude Oil Prices: Brent - Europe",
        units="Dollars per Barrel", frequency="monthly", seasonal_adjustment="NSA",
        publication_lag_q=0, revision_history="Unrevised market price",
        vintage_availability="Unrevised (latest = real-time)",
        transformation="Quarterly average -> annualized q/q log change (capped/winsorized only if specified; raw used by default)",
        institutional_comparability="Common global energy price shock across all 6 economies (converted/tested in USD and local-FX adjusted).",
        known_limitations="Global commodity price; partly endogenous to global aggregate demand.",
    ),
    SeriesSpec(
        role="import_def", country="US", source="FRED (BEA)", series_id="B021RG3Q086SBEA",
        definition="Imports of Goods and Services (Implicit Chain-Type Price Index)",
        units="Index 2017=100", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="NIPA revisions",
        vintage_availability="ALFRED available",
        transformation="Annualized q/q log change",
        institutional_comparability="Direct import price inflation for US; international economies use BIS NEER + Brent oil proxy.",
        known_limitations="Includes imported energy; collinearity with Brent oil monitored via VIF/regularization.",
    ),
    SeriesSpec(
        role="policy_rate", country="US", source="FRED (Board of Governors)", series_id="FEDFUNDS",
        definition="Federal Funds Effective Rate",
        units="Percent per annum", frequency="monthly", seasonal_adjustment="NSA",
        publication_lag_q=0, revision_history="Unrevised market/policy rate",
        vintage_availability="Unrevised (latest = real-time)",
        transformation="Quarterly average (level in percent)",
        institutional_comparability="Directly comparable to BIS Central Bank Policy Rates across all 6 economies.",
        known_limitations="Constrained by effective lower bound (2009-2015, 2020-2021); omits quantitative easing shadow stance.",
    ),
    SeriesSpec(
        role="yield_10y", country="US", source="FRED (Board of Governors)", series_id="GS10",
        definition="Market Yield on U.S. Treasury Securities at 10-Year Constant Maturity",
        units="Percent per annum", frequency="monthly", seasonal_adjustment="NSA",
        publication_lag_q=0, revision_history="Unrevised market yield",
        vintage_availability="Unrevised (latest = real-time)",
        transformation="Quarterly average (level in percent); used for yield curve slope & effective debt service proxy",
        institutional_comparability="Directly comparable to OECD 10Y sovereign yields across all 6 economies.",
        known_limitations="Mixes expected short rates, inflation expectations, and term/convenience premia.",
    ),
    SeriesSpec(
        role="gov_debt_gdp", country="US", source="FRED (Treasury / OMB)", series_id="GFDEGDQ188S",
        definition="Federal Debt: Total Public Debt as Percent of Gross Domestic Product",
        units="Percent of GDP", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="Revised with GDP denominator",
        vintage_availability="ALFRED available",
        transformation="Level (% of GDP) and quarterly change",
        institutional_comparability="Gross federal debt (includes intragovernmental holdings); BIS QUSGAM770A used for cross-country general-government comparability.",
        known_limitations="Gross rather than net debt; face value rather than market value (important caveat for FTPL revaluation).",
    ),
    SeriesSpec(
        role="gov_receipts", country="US", source="FRED (BEA)", series_id="FGRECPT",
        definition="Federal Government Current Receipts",
        units="Billions of Dollars (SAAR)", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="NIPA revisions",
        vintage_availability="ALFRED available",
        transformation="Percent of Nominal GDP (100 * FGRECPT / GDP)",
        institutional_comparability="Federal NIPA current receipts (excludes state/local governments).",
        known_limitations="Excludes capital transfers; 1-quarter lag.",
    ),
    SeriesSpec(
        role="gov_expend", country="US", source="FRED (BEA)", series_id="FGEXPND",
        definition="Federal Government Current Expenditures",
        units="Billions of Dollars (SAAR)", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="NIPA revisions",
        vintage_availability="ALFRED available",
        transformation="Percent of Nominal GDP (100 * FGEXPND / GDP); Primary Surplus = (FGRECPT - FGEXPND + Interest)/GDP",
        institutional_comparability="Federal NIPA current expenditures.",
        known_limitations="Excludes federal net investment/capital account; reconciled against GFDEGDQ188S via stock-flow adjustment.",
    ),
    SeriesSpec(
        role="gov_interest", country="US", source="FRED (BEA)", series_id="A091RC1Q027SBEA",
        definition="Federal Government Current Expenditures: Interest Payments",
        units="Billions of Dollars (SAAR)", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="NIPA revisions",
        vintage_availability="ALFRED available",
        transformation="Percent of Nominal GDP; added back to net saving to isolate primary fiscal balance",
        institutional_comparability="Exact NIPA accounting separation of primary vs interest outlays.",
        known_limitations="Nominal interest (not inflation-adjusted).",
    ),
    SeriesSpec(
        role="gov_transfers", country="US", source="FRED (BEA)", series_id="A084RC1Q027SBEA",
        definition="Federal Government Current Transfer Payments: Government Social Benefits",
        units="Billions of Dollars (SAAR)", frequency="quarterly", seasonal_adjustment="SA",
        publication_lag_q=1, revision_history="NIPA revisions",
        vintage_availability="ALFRED available",
        transformation="Percent of Nominal GDP; directly measures pandemic fiscal transfers (CARES/ARP)",
        institutional_comparability="Observable completed federal household transfers.",
        known_limitations="Federal level only.",
    ),
    SeriesSpec(
        role="priv_credit_gdp", country="US", source="FRED (BIS)", series_id="QUSPAM770A",
        definition="Total Credit to Private Non-Financial Sector, Adjusted for Breaks (% of GDP)",
        units="Percent of GDP", frequency="quarterly", seasonal_adjustment="NSA",
        publication_lag_q=2, revision_history="BIS quarterly updates and break adjustments",
        vintage_availability="Latest revised (no historical ALFRED vintages for BIS series; documented)",
        transformation="Level (% of GDP) and 4Q / 1Q change; debt-service proxy = i_t * cr_t / 100",
        institutional_comparability="Harmonized BIS definition across ALL 6 economies!",
        known_limitations="2-quarter publication lag (lags US macro releases by ~1 quarter); revised data only.",
    ),
    SeriesSpec(
        role="neer", country="US", source="FRED (BIS)", series_id="NBUSBIS",
        definition="Nominal Broad Effective Exchange Rate for United States",
        units="Index 2020=100", frequency="monthly", seasonal_adjustment="NSA",
        publication_lag_q=0, revision_history="Unrevised market index (periodic trade-weight rebasing)",
        vintage_availability="Unrevised",
        transformation="Quarterly average -> annualized q/q depreciation -400*ln(NEER_t/NEER_{t-1})",
        institutional_comparability="Harmonized BIS broad trade-weighted NEER across ALL 6 economies!",
        known_limitations="Trade-weighted nominal rate, not bilateral USD rate.",
    ),
    SeriesSpec(
        role="mich_exp", country="US", source="FRED (Univ. of Michigan)", series_id="MICH",
        definition="University of Michigan: Inflation Expectation (Median 1-Year Ahead)",
        units="Percent", frequency="monthly", seasonal_adjustment="NSA",
        publication_lag_q=0, revision_history="Unrevised after final monthly release",
        vintage_availability="Real-time unrevised (latest = real-time)",
        transformation="Quarterly average (level in percent)",
        institutional_comparability="Household survey inflation expectations (distinct from professional SPF and market breakevens).",
        known_limitations="Known upward level bias relative to CPI (~0.5-1.0 pp) and strong sensitivity to gasoline prices.",
    ),
    SeriesSpec(
        role="t5yifr", country="US", source="FRED (St. Louis Fed)", series_id="T5YIFR",
        definition="5-Year, 5-Year Forward Inflation Expectation Rate (TIPS Breakeven)",
        units="Percent", frequency="daily", seasonal_adjustment="NSA",
        publication_lag_q=0, revision_history="Unrevised market rate",
        vintage_availability="Unrevised (available from 2003Q1 onward)",
        transformation="Quarterly average (level in percent)",
        institutional_comparability="Market-based long-run inflation compensation (US measurement sensitivity only; starts 2003).",
        known_limitations="Conflates expected inflation with inflation risk premium and TIPS liquidity premium (notably in 2008 & Mar 2020).",
    ),
    SeriesSpec(
        role="bis_gov_debt_gdp", country="US", source="FRED (BIS)", series_id="QUSGAM770A",
        definition="General Government Total Credit at Market Value (% of GDP, BIS)",
        units="Percent of GDP", frequency="quarterly", seasonal_adjustment="NSA",
        publication_lag_q=2, revision_history="BIS quarterly updates",
        vintage_availability="Latest revised",
        transformation="Level (% of GDP); used in cross-country panel for harmonized general-government comparability",
        institutional_comparability="Harmonized BIS general-government debt at market value across ALL 6 economies (includes state/local).",
        known_limitations="2-quarter lag; market value fluctuates with bond yields (actually closer to FTPL market-value debt than face value!).",
    ),
]

# Cross-country harmonized series mapping (for GBR, EA, CAN, AUS, JPN — plus US uses harmonized BIS equivalents in cross-country panel!)
INTL_FRED_SERIES: Dict[str, Dict[str, str]] = {
    "US": {
        "real_gdp": "GDPC1",
        "unrate": "UNRATE",
        "yield_10y": "GS10",
        "gov_debt_gdp": "QUSGAM770A",
        "priv_credit_gdp": "QUSPAM770A",
        "neer": "NBUSBIS",
        "wage": "AHETPI",
    },
    "GBR": {
        "real_gdp": "NGDPRSAXDCGBQ",
        "unrate": "LRHUTTTTGBM156S",
        "yield_10y": "IRLTLT01GBM156N",
        "gov_debt_gdp": "QGBGAM770A",
        "priv_credit_gdp": "QGBPAM770A",
        "neer": "NBGBBIS",
        "wage": "LCEAMN01GBQ661S",
    },
    "EA": {
        "real_gdp": "CLVMEURSCAB1GQEA19",
        "unrate_pre2000": "LRHUTTTTEZM156S",  # spliced cleanly with live ECB LFSI (2000-2026)
        "yield_10y": "IRLTLT01EZM156N",
        "gov_debt_gdp": "QXMGAM770A",
        "priv_credit_gdp": "QXMPAM770A",
        "neer": "NBXMBIS",
        "hicp_alt": "CP0000EZ19M086NEST",
    },
    "CAN": {
        "real_gdp": "NGDPRSAXDCCAQ",
        "unrate": "LRUNTTTTCAM156S",
        "yield_10y": "IRLTLT01CAM156N",
        "gov_debt_gdp": "QCAGAM770A",
        "priv_credit_gdp": "QCAPAM770A",
        "neer": "NBCABIS",
    },
    "AUS": {
        "real_gdp": "NGDPRSAXDCAUQ",
        "unrate": "LRUNTTTTAUM156S",
        "yield_10y": "IRLTLT01AUM156N",
        "gov_debt_gdp": "QAUGAM770A",
        "priv_credit_gdp": "QAUPAM770A",
        "neer": "NBAUBIS",
        "wage": "LCEAMN01AUQ661S",
    },
    "JPN": {
        "real_gdp": "JPNRGDPEXP",
        "unrate": "LRUNTTTTJPM156S",
        "policy_rate_call": "IRSTCI01JPM156N",
        "yield_10y": "IRLTLT01JPM156N",
        "gov_debt_gdp": "QJPGAM770A",
        "priv_credit_gdp": "QJPPAM770A",
        "neer": "NBJPBIS",
        "wage": "LCEAMN01JPQ661S",
    },
}

# BIS REF_AREA codes corresponding to our 6 country codes
BIS_AREA_MAP = {
    "US": "US",
    "GBR": "GB",
    "EA": "XM",
    "CAN": "CA",
    "AUS": "AU",
    "JPN": "JP",
}

ALFRED_REALTIME_SERIES = ["CPIAUCNS", "PCEPI", "PCEPILFE", "UNRATE", "GDPC1"]


# Formal Measurement Ontology: maps theoretical constructs -> operational definitions -> observables -> alternatives
MEASUREMENT_ONTOLOGY = {
    "price_inflation": {
        "theoretical_concept": "Aggregate rate of change of the general money price level of final goods and services.",
        "is_latent": False,
        "operational_definition": "Annualized quarterly log-change of consumer price index: pi_t = 400 * ln(P_t / P_{t-1}), and h-quarter annualized cumulative rate (400/h) * ln(P_{t+h} / P_t).",
        "primary_observable": {"US": "CPIAUCSL (SA CPI-U)", "Cross-Country": "BIS WS_LONG_CPI (harmonized national CPI, seasonally adjusted recursively inside training window or YoY/SA)"},
        "measurement_procedure": "Quarterly arithmetic mean of monthly index levels, then log-differenced; multi-horizon targets computed over exact h-quarter span.",
        "bridging_assumptions": "Fixed-basket consumer index approximates aggregate price level; shelter/OER imputation reflects true housing costs.",
        "alternative_measurements": ["Core CPI (CPILFESL)", "Headline PCE (PCEPI)", "Core PCE (PCEPILFE)", "GDP Deflator (GDPDEF)", "ALFRED first-release CPIAUCNS / PCEPI"],
        "measurement_uncertainty": "Headline vs Core differs sharply during energy shocks; CPI vs PCE differs by ~0.3-0.5 pp/yr due to formula/weight differences; PCE revises by up to 0.4 pp.",
    },
    "productive_capacity_and_slack": {
        "theoretical_concept": "Distance of current aggregate production and labor utilization from non-inflationary productive capacity (Y* or NAIRU u*).",
        "is_latent": True,
        "operational_definition": "Strictly one-sided real-time unemployment slack: slack_t = -(u_t - u*_{t|t}), where u*_{t|t} is the trailing 20-quarter rolling median (or expanding mean with min 12Q) computed using ONLY data <= t.",
        "primary_observable": {"US": "UNRATE", "Cross-Country": "OECD/ECB harmonized unemployment rate"},
        "measurement_procedure": "One-sided backward-looking trend filter guaranteeing zero future data leakage.",
        "bridging_assumptions": "Labor market slack tracks aggregate productive capacity; slow-moving trend captures structural NAIRU shifts without future lookahead.",
        "alternative_measurements": ["One-sided Hamilton (2018) real GDP output gap (GDPC1)", "Direct Industrial Capacity Utilization deviation (TCU, US only, no latent GDP filter)"],
        "measurement_uncertainty": "High: potential output and NAIRU are unobservable; two-sided filters (e.g. full-sample HP) induce severe future leakage and are prohibited.",
    },
    "inflation_expectations": {
        "theoretical_concept": "Forward-looking subjective probability mean of future aggregate price inflation held by price- and wage-setters.",
        "is_latent": True,
        "operational_definition": "Observable survey expectations (US: Michigan 1Y MICH or SPF 1Y median CPI) and cross-country recursive adaptive anchored expectations pi^e_t = (1-lam)*pi^e_{t-1} + lam*pi_{t-1} initialized at central bank target pi*.",
        "primary_observable": {"US": "MICH (Michigan 1Y survey) / SPF 1Y CPI", "Cross-Country": "Recursive anchored adaptive expectation (lam=0.20, anchored at central bank target)"},
        "measurement_procedure": "Quarterly average of monthly survey (US); strictly recursive causal filter for cross-country.",
        "bridging_assumptions": "Household/professional survey medians proxy firm price-setting expectations.",
        "alternative_measurements": ["US 5Y5Y TIPS breakeven (T5YIFR, 2003+)", "SPF 1-Year CPI median", "Purely backward-looking lagged inflation (psi = 0)"],
        "measurement_uncertainty": "High: MICH reflects gasoline salience and has ~0.6 pp upward bias; TIPS breakevens include liquidity and inflation-risk premia.",
    },
    "fiscal_backing_and_impulse": {
        "theoretical_concept": "Separates (a) observable current fiscal demand injection (primary deficit & transfers) from (b) latent FTPL fiscal backing (expected present value of future primary surpluses relative to outstanding nominal debt).",
        "is_latent": True,
        "operational_definition": (
            "(a) Observable primary deficit ratio d_t = -s_t^prim = (FGEXPND - FGRECPT - Interest)/GDP (US NIPA) or debt-law-of-motion implied primary impulse (cross-country); "
            "(b) Bounded operational FTPL proxy: unfunded fiscal impulse = max(0, d_t - gamma_hat * (b_{t-1} - b_bar)) + excess nominal debt growth adjusted for real growth and target inflation."
        ),
        "primary_observable": {"US": "FGRECPT, FGEXPND, A091RC1Q027SBEA, A084RC1Q027SBEA, GFDEGDQ188S", "Cross-Country": "BIS general-government debt/GDP Q*GAM770A + debt law of motion"},
        "measurement_procedure": "Exact accounting identity decomposition for US; accounting-consistent debt-evolution residual for cross-country panel.",
        "bridging_assumptions": "Current unfunded deficits and debt-ratio jumps proxy news about future primary backing ONLY if agents extrapolate fiscal regime persistence. Cannot directly observe expected PV of future surpluses (Lean active_passive_same_path).",
        "alternative_measurements": ["Federal household transfers/GDP (A084RC1Q027SBEA/GDP)", "BIS market-value general-government debt change (QUSGAM770A)", "Federal face-value debt/GDP (GFDEGDQ188S)"],
        "measurement_uncertainty": "Very high for FTPL valuation (expected future surpluses are fundamentally latent); low for completed historical fiscal transfers and current primary deficits.",
    },
    "distributional_conflict_and_wages": {
        "theoretical_concept": "Competing claims of workers and firms over real income shares (target wage share omega_w vs target firm mark-up / accepted wage share omega_f).",
        "is_latent": True,
        "operational_definition": "Observable nominal wage growth (AHETPI / ULCNFB / OECD hourly earnings) and one-sided labor-share gap (PRS85006173 log-deviation from expanding historical mean).",
        "primary_observable": {"US": "ULCNFB, AHETPI, PRS85006173", "Cross-Country": "OECD hourly earnings LCEAMN01* (available US, GBR, AUS, JPN; unavailable harmonized for CAN/EA)"},
        "measurement_procedure": "Annualized q/q log change of nominal wage index; one-sided detrended labor share.",
        "bridging_assumptions": "Target wage share omega_w and target margin omega_f are approximated by slow-moving historical means (cannot be directly observed).",
        "alternative_measurements": ["Unit Labor Costs (ULCNFB) vs Average Hourly Earnings (AHETPI)"],
        "measurement_uncertainty": "High: target shares are latent; AHE suffered severe workforce composition bias in 2020Q2.",
    },
    "energy_and_import_cost_push": {
        "theoretical_concept": "Exogenous or external commodity, energy, and exchange-rate cost shocks entering domestic production and consumer baskets.",
        "is_latent": False,
        "operational_definition": "Annualized q/q log change in Brent crude oil (MCOILBRENTEU) and import price deflator (US B021RG3Q086SBEA) / BIS NEER depreciation (-400*Delta ln NEER).",
        "primary_observable": {"US": "MCOILBRENTEU, B021RG3Q086SBEA, NBUSBIS", "Cross-Country": "MCOILBRENTEU + BIS NEER NB*BIS"},
        "measurement_procedure": "Quarterly average of monthly market series, log-differenced.",
        "bridging_assumptions": "Oil and exchange-rate movements are treated as cost-push inputs; in reality partly endogenous to global demand and monetary policy.",
        "alternative_measurements": ["WTI crude oil (MCOILWTICO)", "Local-currency Brent oil (Brent / NEER)"],
        "measurement_uncertainty": "Low measurement error (market prices); moderate endogeneity risk in causal interpretation.",
    },
    "monetary_and_private_credit_conditions": {
        "theoretical_concept": "Central bank policy stance, real interest rate transmission, private bank credit creation, and private-sector debt-service burden.",
        "is_latent": False,
        "operational_definition": "Policy rate (FEDFUNDS / BIS CBPOL), ex-ante real rate (i_t - pi^e_t), quarterly change in BIS private credit/GDP (Delta cr_t), and private debt-service proxy (i_t * cr_t / 100).",
        "primary_observable": {"US": "FEDFUNDS, GS10, QUSPAM770A", "Cross-Country": "BIS WS_CBPOL, OECD 10Y yields, BIS Q*PAM770A"},
        "measurement_procedure": "Quarterly averages of policy/bond rates; BIS quarterly credit/GDP ratios.",
        "bridging_assumptions": "Equilibrium real rate r* is latent and estimated via one-sided recursive mean; shadow QE effects are omitted at the ZLB.",
        "alternative_measurements": ["10Y sovereign yield (long-rate transmission) vs policy rate", "Yield curve spread (10Y - policy rate)"],
        "measurement_uncertainty": "Low for nominal rates; moderate for r* and ZLB shadow stance; 2-quarter publication lag for BIS credit.",
    },
}


def catalog_as_dicts() -> dict:
    return {
        "countries": {k: asdict(v) for k, v in COUNTRIES.items()},
        "us_series": [asdict(s) for s in US_FRED_SPECS],
        "intl_fred_series": INTL_FRED_SERIES,
        "bis_area_map": BIS_AREA_MAP,
        "alfred_realtime_series": ALFRED_REALTIME_SERIES,
        "measurement_ontology": MEASUREMENT_ONTOLOGY,
    }
