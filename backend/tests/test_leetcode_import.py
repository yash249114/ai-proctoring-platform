from services.scraper_service import _leetcode_slug, parse_leetcode_question

OLD = (
    "<p>Given an array of integers <code>nums</code>&nbsp;and an integer <code>target</code>, return indices.</p>"
    "<p>&nbsp;</p><p><strong class=\"example\">Example 1:</strong></p>"
    "<pre><strong>Input:</strong> nums = [2,7,11,15], target = 9\n<strong>Output:</strong> [0,1]\n"
    "<strong>Explanation:</strong> Because nums[0] + nums[1] == 9, we return [0, 1].\n</pre>"
    "<p><strong class=\"example\">Example 2:</strong></p>"
    "<pre><strong>Input:</strong> nums = [3,2,4], target = 6\n<strong>Output:</strong> [1,2]\n</pre>"
    "<p>&nbsp;</p><p><strong>Constraints:</strong></p><ul><li><code>2 &lt;= nums.length &lt;= 10<sup>4</sup></code></li>"
    "<li>Only one valid answer exists.</li></ul><p>&nbsp;</p><p><strong>Follow-up:</strong> Can you do better than O(n<sup>2</sup>)?</p>"
)
NEW = (
    "<p>Given a string <code>s</code>, return its length.</p><p><strong class=\"example\">Example 1:</strong></p>"
    "<div class=\"example-block\"><p><strong>Input:</strong> <span class=\"example-io\">s = \"abc\"</span></p>"
    "<p><strong>Output:</strong> <span class=\"example-io\">3</span></p></div>"
    "<p><strong>Constraints:</strong></p><ul><li><code>1 &lt;= s.length &lt;= 100</code></li></ul>"
)


def q(html, **kw):
    return {"title": "Two Sum", "content": html, "difficulty": "Easy", "topicTags": [{"name": "Array"}, {"name": "Hash Table"}],
            "exampleTestcases": "[2,7,11,15]\n9\n[3,2,4]\n6", "metaData": '{"params":[{"name":"nums"},{"name":"target"}]}', **kw}


def test_old_format():
    r = parse_leetcode_question(q(OLD))
    assert r["description"].startswith("Given an array of integers nums and an integer target")
    assert "Example" not in r["description"].split("Follow")[0]
    assert [e["output"] for e in r["examples"]] == ["[0,1]", "[1,2]"]
    assert r["examples"][0]["input"] == "nums = [2,7,11,15], target = 9"
    assert r["examples"][0]["stdin"] == "[2,7,11,15]\n9" and r["examples"][1]["stdin"] == "[3,2,4]\n6"
    assert r["sample_input"] == "[2,7,11,15]\n9" and r["sample_output"] == "[0,1]"
    assert "2 <= nums.length <= 10^4" in r["constraints"] and "Only one valid answer exists." in r["constraints"]
    assert "Follow-up" in r["description"] and "O(n^2)" in r["description"]
    assert r["difficulty"] == "easy" and r["tags"] == ["Array", "Hash Table"]


def test_new_format():
    r = parse_leetcode_question(q(NEW, exampleTestcases='"abc"', metaData='{"params":[{"name":"s"}]}'))
    assert r["examples"][0]["input"] == 's = "abc"' and r["examples"][0]["output"] == "3"
    assert r["constraints"] == "1 <= s.length <= 100"


def test_slug():
    assert _leetcode_slug("https://leetcode.com/problems/two-sum/description/?envType=daily") == "two-sum"
    assert _leetcode_slug("leetcode.com/problems/two-sum") == "two-sum"
    assert _leetcode_slug("https://leetcode.com/explore/") is None
