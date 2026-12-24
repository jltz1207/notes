---
title: Research Assistant 專案：設計與 Parent Graph
aliases: [research assistant, parent graph, ResearchGraphState]
tags: [langgraph, agent, python, project, subgraph, map-reduce, human-in-the-loop]
created: 2026-08-17
related: ["[[02-generate-analysts-subgraph]]", "[[03-conduct-interview-subgraph]]", "[[03-parallel-branch]]"]
updated: 2026-10-28
---
# Research Assistant 專案：設計與 Parent Graph

## 1. 設計

### 1.1 Manager（規劃）

- 建立一組 Analyst Persona，每個 analyst 被指派一個要調查的子主題。
- 在花 token 做研究之前，graph 會 interrupt，讓人類審核。
  - 見 [02-generate-analysts-subgraph.md](02-generate-analysts-subgraph.md)。

---
### 1.2 訪談階段

- 每個 analyst 是一個 sub-graph。
- 每個 analyst 向一個 AI Expert 提問。
- 對話歷史留在 sub-graph 裡，只回傳最終的 insight。
  - 見 [03-conduct-interview-subgraph.md](03-conduct-interview-subgraph.md)。

---
### 1.3 執行流程

- **[MAP]**：用 `Send()` 同時啟動所有 analyst sub-graph。
- **[REDUCE]**：結果匯進最後的 Writer Node。
- 把所有 insight 組合進同一個 context window。

---
## 2. Demo 流程

1. user 提供一個 topic。
2. 系統把 5 個子主題 / theme 分配給 5 個 analyst。
3. **Human-in-the-Loop**：user 核准 / 編輯這 5 個 analyst。
4. **訪談**（每個 analyst 各做一次）：
   1. analyst 向 Expert AI 提問（產生問題）。
   2. 平行搜尋：
      - LLM 產生 web search / retrieval 用的 query → web search
      - LLM 產生 wiki search 用的 query → wiki search
   3. Expert AI 產生答案（依據 analyst 的問題和提供的 source）。
   4. 寫一個 section（依據對話和 source）。
5. **寫報告**（平行）：
   1. 同時寫：
      - Introduction
      - Report（拿 5 個 analyst 的 section 當 context）
      - Conclusion
   2. 組合 [Introduction + Report + Conclusion]，去掉重複的 citation。

![Research Assistant 的完整 graph：__start__ → create_analysts ⇄ human_feedback（interrupt = before）→ conduct_interview subgraph（__start__ → ask_question → 平行 search_web / search_wikipedia → answer_question →（可 loop 回 ask_question）→ save_interview → write_section）→ 平行 write_conclusion / write_introduction / write_report → finalize_report → __end__](images/research-assistant-graph.png)

---
## 3. Parent Graph 實作

### 3.1 State 與 Map 步驟

```python
import operator
from typing import List, Annotated
from typing_extensions import TypedDict

class ResearchGraphState(TypedDict):
    topic: str # Research topic
    max_analysts: int # Number of analysts
    human_analyst_feedback: str # Human feedback
    analysts: List[Analyst] # Analyst asking questions
    sections: Annotated[list, operator.add] # Send() API key
    introduction: str # Introduction for the final report
    content: str # Content for the final report
    conclusion: str # Conclusion for the final report
    final_report: str # Final report

from langgraph.types import Send # updated in 1.0

def initiate_all_interviews(state: ResearchGraphState):
    """ This is the "map" step where we run each interview sub-graph using Send API """

    # Check if human feedback
    human_analyst_feedback=state.get('human_analyst_feedback')
    if human_analyst_feedback:
        # Return to create_analysts
        return "create_analysts"

    # Otherwise kick off interviews in parallel via Send() API
    else:
        topic = state["topic"]
        return [Send("conduct_interview", {"analyst": analyst,
                                           "messages": [HumanMessage(
                                               content=f"So you said you were writing an article on {topic}?"
                                           )
                                                       ]}) for analyst in state["analysts"]]
```

- `sections` 用 `operator.add`：每個 `conduct_interview` 分身寫回一個 section，平行寫入時才不會互相覆蓋。
- 有 human feedback 時回到 `create_analysts` 重做，沒有才 fan-out。

---
### 3.2 寫報告本體（write_report）

```python
report_writer_instructions = """You are a technical writer creating a report on this overall topic:

{topic}

You have a team of analysts. Each analyst has done two things:

1. They conducted an interview with an expert on a specific sub-topic.
2. They write up their finding into a memo.

Your task:

1. You will be given a collection of memos from your analysts.
2. Think carefully about the insights from each memo.
3. Consolidate these into a crisp overall summary that ties together the central ideas from all of the memos.
4. Summarize the central points in each memo into a cohesive single narrative.

To format your report:

1. Use markdown formatting.
2. Include no pre-amble for the report.
3. Use no sub-heading.
4. Start your report with a single title header: ## Insights
5. Do not mention any analyst names in your report.
6. Preserve any citations in the memos, which will be annotated in brackets, for example [1] or [2].
7. Create a final, consolidated list of sources and add to a Sources section with the `## Sources` header.
8. List your sources in order and do not repeat.

[1] Source 1
[2] Source 2

Here are the memos from your analysts to build your report from:

{context}"""

def write_report(state: ResearchGraphState):
    # Full set of sections
    sections = state["sections"]
    topic = state["topic"]

    # Concat all sections together
    formatted_str_sections = "\n\n".join([f"{section}" for section in sections])

    # Summarize the sections into a final report
    system_message = report_writer_instructions.format(topic=topic, context=formatted_str_sections)
    report = llm.invoke([SystemMessage(content=system_message)]+[HumanMessage(content=f"Write a report based upon these memos.")])
    return {"content": report.content}
```

---
### 3.3 寫 introduction 與 conclusion

```python
intro_conclusion_instructions = """You are a technical writer finishing a report on {topic}

You will be given all of the sections of the report.

You job is to write a crisp and compelling introduction or conclusion section.

The user will instruct you whether to write the introduction or conclusion.

Include no pre-amble for either section.

Target around 100 words, crisply previewing (for introduction) or recapping (for conclusion) all of the sections of the report.

Use markdown formatting.

For your introduction, create a compelling title and use the # header for the title.

For your introduction, use ## Introduction as the section header.

For your conclusion, use ## Conclusion as the section header.

Here are the sections to reflect on for writing: {formatted_str_sections}"""

def write_introduction(state: ResearchGraphState):
    # Full set of sections
    sections = state["sections"]
    topic = state["topic"]

    # Concat all sections together
    formatted_str_sections = "\n\n".join([f"{section}" for section in sections])

    # Summarize the sections into a final report

    instructions = intro_conclusion_instructions.format(topic=topic, formatted_str_sections=formatted_str_sections)
    intro = llm.invoke([instructions]+[HumanMessage(content=f"Write the report introduction")])
    return {"introduction": intro.content}

def write_conclusion(state: ResearchGraphState):
    # Full set of sections
    sections = state["sections"]
    topic = state["topic"]

    # Concat all sections together
    formatted_str_sections = "\n\n".join([f"{section}" for section in sections])

    # Summarize the sections into a final report

    instructions = intro_conclusion_instructions.format(topic=topic, formatted_str_sections=formatted_str_sections)
    conclusion = llm.invoke([instructions]+[HumanMessage(content=f"Write the report conclusion")])
    return {"conclusion": conclusion.content}
```

---
### 3.4 Reduce 步驟（finalize_report）

```python
def finalize_report(state: ResearchGraphState):
    """ The is the "reduce" step where we gather all the sections, combine them, and reflect on them to write the intro/conclusion """
    # Save full final report
    content = state["content"]
    if content.startswith("## Insights"):
        content = content.strip("## Insights")
    if "## Sources" in content:
        try:
            content, sources = content.split("\n## Sources\n")
        except:
            sources = None
    else:
        sources = None

    final_report = state["introduction"] + "\n\n---\n\n" + content + "\n\n---\n\n" + state["conclusion"]
    if sources is not None:
        final_report += "\n\n## Sources\n" + sources
    return {"final_report": final_report}
```

---
### 3.5 組 graph

```python
# Add nodes and edges
builder = StateGraph(ResearchGraphState)
builder.add_node("create_analysts", create_analysts)
builder.add_node("human_feedback", human_feedback)
builder.add_node("conduct_interview", interview_builder.compile())
builder.add_node("write_report",write_report)
builder.add_node("write_introduction",write_introduction)
builder.add_node("write_conclusion",write_conclusion)
builder.add_node("finalize_report",finalize_report)

# Logic
builder.add_edge(START, "create_analysts")
builder.add_edge("create_analysts", "human_feedback")
builder.add_conditional_edges("human_feedback", initiate_all_interviews, ["create_analysts", "conduct_interview"])
builder.add_edge("conduct_interview", "write_report")
builder.add_edge("conduct_interview", "write_introduction")
builder.add_edge("conduct_interview", "write_conclusion")
builder.add_edge(["write_conclusion", "write_report", "write_introduction"], "finalize_report")
builder.add_edge("finalize_report", END)

# Compile
memory = MemorySaver()
graph = builder.compile(interrupt_before=['human_feedback'], checkpointer=memory)
display(Image(graph.get_graph(xray=1).draw_mermaid_png()))
```

- `add_edge([...三個 writer...], "finalize_report")`：等三個平行的 writer 都完成才執行 reduce，見 [03-parallel-branch.md](../../agent/08-subgraph-and-parallel/03-parallel-branch.md) <u>Section 4</u>。
