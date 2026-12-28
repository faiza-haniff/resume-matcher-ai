
import pytest

from src.matcher.taxonomy.normalizer import extract_skills


def test_python_detection():
    result = extract_skills("I have experience in Python")
    assert "python" in result["canonical_skills"]


def test_python_alias():
    result = extract_skills("I use python3 and py")
    assert "python" in result["canonical_skills"]


def test_nodejs_alias():
    result = extract_skills("Experienced in NodeJS")
    assert "nodejs" in result["canonical_skills"]


def test_nodejs_punctuation():
    result = extract_skills("I develop using Node.js")
    assert "nodejs" in result["canonical_skills"]


def test_scikit_learn_alias():
    result = extract_skills("I use sklearn")
    assert "scikit-learn" in result["canonical_skills"]


def test_cpp_detection():
    result = extract_skills("C++ programming experience")
    assert "cpp" in result["canonical_skills"]


def test_csharp_detection():
    result = extract_skills("Experienced in C#")
    assert "csharp" in result["canonical_skills"]


def test_dotnet_detection():
    result = extract_skills("Worked with .NET framework")
    assert "dotnet" in result["canonical_skills"]


def test_go_not_google():
    result = extract_skills("Google Sheets and good leadership")
    assert "go" not in result["canonical_skills"]


def test_r_not_react():
    result = extract_skills("React development experience")
    assert "r" not in result["canonical_skills"]


def test_c_not_inside_cpp():
    result = extract_skills("C++ developer")
    assert "c" not in result["canonical_skills"]


def test_duplicate_skills():
    result = extract_skills("Python, python3, PYTHON")
    assert result["canonical_skills"].count("python") == 1


def test_empty_text():
    result = extract_skills("")
    assert result["canonical_skills"] == []
    assert result["raw_matched_aliases"] == []


def test_whitespace_text():
    result = extract_skills("   ")
    assert result["canonical_skills"] == []


def test_multiple_skills():
    result = extract_skills("Python, Java, React and Docker")
    skills = result["canonical_skills"]

    assert "python" in skills
    assert "java" in skills
    assert "react" in skills
    assert "docker" in skills


def test_case_insensitive():
    result = extract_skills("PYTHON AND NODE.JS")
    assert "python" in result["canonical_skills"]
    assert "nodejs" in result["canonical_skills"]


def test_false_positive_google():
    result = extract_skills("Google Cloud and Google Sheets")
    assert "go" not in result["canonical_skills"]


def test_sorted_unique_results():
    result = extract_skills("Python, Java, Docker, Python")
    skills = result["canonical_skills"]

    assert skills == sorted(set(skills))


def test_raw_aliases_returned():
    result = extract_skills("I know sklearn and NodeJS")

    assert len(result["raw_matched_aliases"]) >= 2


def test_non_string_input():
    result = extract_skills(None)
    assert result["canonical_skills"] == []
    assert result["raw_matched_aliases"] == []
