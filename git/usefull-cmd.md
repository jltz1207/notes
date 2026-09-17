- 用 -- 加 pathspec
- search for the text on all branches
```
git grep "codeTextSplit(string" $(git branch -r | grep -v '\->' | sed 's/^ *//') -- "**/viewStaffSalary.aspx.cs"
```