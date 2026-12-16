"""UrbanPulse-3B R9: Apache-2.0 Program-Aided Municipal QA System (HuggingFaceTB/SmolLM3-3B, #35849 compliant)."""

__version__ = "4.4.1"
DECLARED_GENERATIVE_MODEL = "HuggingFaceTB/SmolLM3-3B"
DECLARED_GENERATIVE_PARAMS = 3_075_098_624
# Per Zindi Staff (`daniil_zindi`) Discussion #35849 #1:
# "We allow one openly available generative model in the 3B class, including models with around 3.1B or 3.2B total parameters."
MAX_3B_CLASS_PARAMS = 3_250_000_000
DECLARED_RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"
MAX_CALLS_PER_QUESTION = 15
MAX_GENERATED_TOKENS_PER_QUESTION = 12_000
R9_MAX_CALLS_CEILING = 8
R9_MAX_TOKENS_CEILING = 9_000
R10_TTC_MAX_CALLS_CEILING = 12
R10_TTC_MAX_TOKENS_CEILING = 10_800
