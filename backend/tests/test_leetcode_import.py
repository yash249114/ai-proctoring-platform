"""LeetCode import: both page formats LeetCode serves, and slug handling."""

import pytest

from services import scraper_service as s

OLD = (
    "<p>Given an array of integers <code>nums</code>&nbsp;and an integer <code>target</code>, return indices.</p>"
    "<p>&nbsp;</p><p><strong class=\"example\">Example 1:</strong></p>"
    "<pre><strong>Input:</strong> nums = [2,7,11,15], target = 9\n<strong>Output:</strong> [0,1]\n"
    "<strong>Explanation:</strong> Because nums[0] + nums[1] == 9, we return [0, 1].\n</pre>"
    "<p><strong class=\"example\">Example 2:</strong></p>"
    "<pre><strong>Input:</strong> nums = [3,2,4], target = 6\n<strong>Output:</strong> [1,2]\n</pre>"
    "<p>&nbsp;</p><p><strong>Constraints:</strong></p><ul><li><code>2 &lt;= nums.length &lt;= 10<sup>4</sup></code></li>"
    "<li>Only one valid answer exists.</li></ul>"
)
NEW = (
    "<p>Given a string <code>s</code>, return its length.</p><p><strong class=\"example\">Example 1:</strong></p>"
    "<div class=\"example-block\"><p><strong>Input:</strong> <span class=\"example-io\">s = \"abc\"</span></p>"
    "<p><strong>Output:</strong> <span class=\"example-io\">3</span></p></div>"
    "<p><strong>Constraints:</strong></p><ul><li><code>1 &lt;= s.length &lt;= 100</code></li></ul>"
)


def parse(html, cases, params):
    return s._scrape_leetcode_graphql({"data": {"question": {
        "title": "T", "content": html, "difficulty": "Easy", "topicTags": [{"name": "Array"}, {"name": "Hash Table"}],
        "exampleTestcaseList": cases, "metaData": '{"params": %s}' % params,
    }}})


def test_old_format():
    r = parse(OLD, ["[2,7,11,15]\n9", "[3,2,4]\n6"], '[{"name":"nums","type":"integer[]"},{"name":"target","type":"integer"}]')
    assert r["test_cases"] == [
        {"input": "[2,7,11,15]\n9", "expected_output": "[0,1]"},
        {"input": "[3,2,4]\n6", "expected_output": "[1,2]"},
    ]
    assert (r["sample_input"], r["sample_output"]) == ("[2,7,11,15]\n9", "[0,1]")
    assert "2 <= nums.length <= 10^4" in r["constraints"] and "Only one valid answer exists." in r["constraints"]
    assert r["description"].startswith("Given an array of integers nums and an integer target")
    assert r["difficulty"] == "easy" and r["tags"] == ["Array", "Hash Table"]


def test_new_format():
    r = parse(NEW, ['"abc"'], '[{"name":"s","type":"string"}]')
    assert r["test_cases"] == [{"input": '"abc"', "expected_output": "3"}]
    assert r["constraints"] == "- 1 <= s.length <= 100"


@pytest.mark.parametrize("url", [
    "https://leetcode.com/problems/two-sum/description/?envType=daily",
    "leetcode.com/problems/two-sum",
])
async def test_slug_from_any_problem_link(url, monkeypatch):
    seen = {}

    class Client:
        def __init__(self, **kw): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): pass
        async def post(self, _url, json, headers):
            seen["slug"] = json["variables"]["titleSlug"]
            raise RuntimeError("stop here")

    monkeypatch.setattr(s.httpx, "AsyncClient", Client)
    await s.scrape_question(url)
    assert seen["slug"] == "two-sum"


async def test_non_problem_link():
    assert "problem link" in (await s.scrape_question("https://leetcode.com/explore/"))["error"]
