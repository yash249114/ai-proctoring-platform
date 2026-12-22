"""Question importer: LeetCode parsing and the site allow-list."""

from app.services.judge import outputs_match
from services.scraper_service import _scrape_leetcode_graphql, _site


def _question(**over):
    q = {
        "title": "Two Sum", "difficulty": "Easy", "topicTags": [{"name": "Array"}],
        "content": "<p>Find two.</p><pre><strong>Input:</strong> nums = [2,7], target = 9\n<strong>Output:</strong> [0,1]\n</pre>"
                   "<p><strong>Constraints:</strong></p><ul><li><code>n &lt;= 10<sup>4</sup></code></li></ul>",
        "exampleTestcaseList": ["[2,7]\n9"],
        "metaData": '{"params":[{"name":"nums","type":"integer[]"},{"name":"target","type":"integer"}]}',
        **over,
    }
    return {"data": {"question": q}}


def test_leetcode_samples_constraints_and_tags():
    r = _scrape_leetcode_graphql(_question())
    assert r["test_cases"] == [{"input": "[2,7]\n9", "expected_output": "[0,1]"}]
    assert r["constraints"] == "- n <= 10^4"
    assert (r["difficulty"], r["tags"]) == ("easy", ["Array"])
    assert "nums (integer[]), target (integer)" in r["description"]


def test_leetcode_drops_samples_that_do_not_pair_up():
    assert _scrape_leetcode_graphql(_question(exampleTestcaseList=["1", "2"]))["test_cases"] == []


def test_leetcode_premium_and_missing():
    assert "Premium" in _scrape_leetcode_graphql(_question(content=None))["error"]
    assert "error" in _scrape_leetcode_graphql({"data": {"question": None}})


def test_only_supported_hosts():
    assert _site("https://www.codechef.com/problems/X") == "codechef.com"
    assert _site("http://127.0.0.1:8000/?leetcode.com") is None
    assert _site("https://leetcode.com.evil.test/problems/x") is None


def test_json_spacing_is_not_a_wrong_answer():
    assert outputs_match("[0, 1]", "[0,1]")
    assert not outputs_match("[1, 0]", "[0,1]")
