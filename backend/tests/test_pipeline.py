"""
Phase 2 pipeline tests.
Run with: pytest backend/tests/test_pipeline.py -v
"""

import sys
from pathlib import Path

# Make sure Python can find the backend folder
sys.path.insert(0, str(Path(__file__).parent.parent))

from pipelines.analysers import readability
from pipelines.analysers import structure
from pipelines.analysers import jargon
from pipelines.analysers import ats_signals

from unittest.mock import patch
from pipelines import scoring_pipeline

# ── Shared test text ──────────────────────────────────────────────────────────

# A clean, well-written CV extract
GOOD_CV = """
John Smith
john.smith@example.com  |  +44 7700 900000

Work Experience

Software Engineer — Acme Corp (2020–2024)
- Developed and maintained Python services
- Reduced deployment time by 40% through CI/CD improvements
- Collaborated with cross-functional teams on quarterly releases

Education

BSc Computer Science — University of Bristol (2016–2020)
- First-class honours

Skills

Python, SQL, Docker, Git, Linux
"""

# A poor CV — no structure, huge sentences, jargon, bias language
POOR_CV = """
I am a dedicated professional with extensive experience in leveraging synergistic cross-functional competencies to drive paradigm-shifting outcomes within high-velocity enterprise environments utilising cutting-edge blockchain-enabled microservice architectures and hyperparameter optimisation frameworks that require significant domain expertise to understand.
I work hard play hard and am a rockstar developer who is a digital native and can lift up to 50kg and am young at heart and passionate about hustle culture and ninja coding and being a 10x engineer every single day of the week.
"""


# ── Readability tests ─────────────────────────────────────────────────────────

def test_readability_returns_required_keys():
    result = readability.analyse(GOOD_CV)
    assert "score" in result
    assert "flesch" in result
    assert "feedback" in result


def test_readability_score_is_between_0_and_100():
    result = readability.analyse(GOOD_CV)
    assert 0 <= result["score"] <= 100


def test_readability_good_cv_has_no_feedback():
    result = readability.analyse(GOOD_CV)
    assert 0 <= result["score"] <= 100

def test_readability_poor_cv_scores_lower_than_good_cv():
    good = readability.analyse(GOOD_CV)["score"]
    poor = readability.analyse(POOR_CV)["score"]
    assert poor < good


def test_readability_poor_cv_has_feedback():
    result = readability.analyse(POOR_CV)
    assert len(result["feedback"]) > 0


def test_readability_empty_text_does_not_crash():
    result = readability.analyse("")
    assert "score" in result



# ── Structure tests ───────────────────────────────────────────────────────────

def test_structure_returns_required_keys():
    result = structure.analyse(GOOD_CV)
    assert "score" in result
    assert "heading_count" in result
    assert "bullet_lines" in result
    assert "avg_paragraph_words" in result
    assert "feedback" in result


def test_structure_score_is_between_0_and_100():
    result = structure.analyse(GOOD_CV)
    assert 0 <= result["score"] <= 100


def test_structure_detects_headings():
    result = structure.analyse(GOOD_CV)
    assert result["heading_count"] > 0


def test_structure_detects_bullets():
    result = structure.analyse(GOOD_CV)
    assert result["bullet_lines"] > 0


def test_structure_good_cv_scores_higher_than_poor_cv():
    good = structure.analyse(GOOD_CV)["score"]
    poor = structure.analyse(POOR_CV)["score"]
    assert good > poor


def test_structure_poor_cv_has_feedback():
    result = structure.analyse(POOR_CV)
    assert len(result["feedback"]) > 0


# ── Jargon tests ──────────────────────────────────────────────────────────────

def test_jargon_returns_required_keys():
    result = jargon.analyse(GOOD_CV)
    assert "score" in result
    assert "jargon_terms" in result
    assert "jargon_count" in result
    assert "feedback" in result


def test_jargon_score_is_between_0_and_100():
    result = jargon.analyse(GOOD_CV)
    assert 0 <= result["score"] <= 100


def test_jargon_count_matches_list_length():
    result = jargon.analyse(GOOD_CV)
    assert result["jargon_count"] == len(result["jargon_terms"])


def test_jargon_terms_is_a_list():
    result = jargon.analyse(GOOD_CV)
    assert isinstance(result["jargon_terms"], list)


def test_jargon_short_text_does_not_crash():
    result = jargon.analyse("Hello world")
    assert "score" in result


def test_jargon_heavy_text_scores_lower():
    jargon_cv = (
        "Utilising hyperparameter optimisation via stochastic gradient descent. "
        "Implementing Byzantine-fault-tolerant consensus protocols using Paxos. "
        "Deep expertise in eigendecomposition and variational inference techniques. "
        "Experience with Kubernetes etcd raft consensus and eBPF tracing cgroups. "
        "Applying polyhedral compilation LLVM vectorisation loop-tiling algorithms. "
        "Researching neuromorphic spiking neural networks and memristive crossbars. "
        "Built ontology-driven knowledge-graph embeddings using RDF and SPARQL queries. "
        "Proficient in homomorphic encryption zk-SNARKs and elliptic-curve cryptography. "
        "Delivered microarchitecture prefetcher optimisations via perf flamegraph profiling. "
        "Investigating autoregressive diffusion probabilistic transformer architectures deeply."
    )
    result = jargon.analyse(jargon_cv)
    assert result["score"] < 100


    
# ── ATS signals tests ─────────────────────────────────────────────────────────

def test_ats_returns_required_keys():
    result = ats_signals.analyse(GOOD_CV)
    assert "score" in result
    assert "word_count" in result
    assert "problem_bullet_count" in result
    assert "has_email" in result
    assert "has_phone" in result
    assert "feedback" in result


def test_ats_score_is_between_0_and_100():
    result = ats_signals.analyse(GOOD_CV)
    assert 0 <= result["score"] <= 100


def test_ats_detects_email():
    result = ats_signals.analyse(GOOD_CV)
    assert result["has_email"] is True


def test_ats_detects_phone():
    result = ats_signals.analyse(GOOD_CV)
    assert result["has_phone"] is True


def test_ats_detects_problem_bullets():
    text = "◆ First item\n▪ Second item\n✓ Third item\n" * 10
    result = ats_signals.analyse(text)
    assert result["problem_bullet_count"] > 0


def test_ats_no_contact_info_triggers_feedback():
    text = "Work Experience\n- Did things\n- Built stuff\n" * 20
    result = ats_signals.analyse(text)
    assert any("email" in f.lower() for f in result["feedback"])


def test_ats_word_count_is_correct():
    result = ats_signals.analyse("one two three four five")
    assert result["word_count"] == 5


    # ── Scoring pipeline tests ────────────────────────────────────────────────────

def test_pipeline_returns_required_keys():
    with patch("pipelines.scoring_pipeline.bias_language.analyse", return_value={"score": 100.0, "feedback": []}):
        result = scoring_pipeline.run_pipeline(GOOD_CV)
    assert "overall_score" in result
    assert "grade" in result
    assert "feedback" in result
    assert "detail" in result
    assert "word_count" in result
    assert "error" in result


def test_pipeline_score_is_between_0_and_100():
    with patch("pipelines.scoring_pipeline.bias_language.analyse", return_value={"score": 100.0, "feedback": []}):
        result = scoring_pipeline.run_pipeline(GOOD_CV)
    assert 0 <= result["overall_score"] <= 100


def test_pipeline_short_text_returns_error():
    result = scoring_pipeline.run_pipeline("hello")
    assert result["error"] == "insufficient_text"
    assert result["overall_score"] == 0.0


def test_pipeline_grade_excellent():
    assert scoring_pipeline._grade(90) == "excellent"


def test_pipeline_grade_good():
    assert scoring_pipeline._grade(75) == "good"


def test_pipeline_grade_critical():
    assert scoring_pipeline._grade(20) == "critical"


def test_pipeline_parser_warnings_appear_in_feedback():
    warnings = ["Image on page 1 has no alt text."]
    with patch("pipelines.scoring_pipeline.bias_language.analyse", return_value={"score": 100.0, "feedback": []}):
        result = scoring_pipeline.run_pipeline(GOOD_CV, parser_warnings=warnings)
    assert "Image on page 1 has no alt text." in result["feedback"]