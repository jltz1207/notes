# \[Project\] research-asistant

## Implementation

### \# Parent Graph 

| import operator from typing import List, Annotated from typing\_extensions import TypedDict class ResearchGraphState(TypedDict):     topic: str *\# Research topic*     max\_analysts: int *\# Number of analysts*     human\_analyst\_feedback: str *\# Human feedback*     analysts: List\[Analyst\] *\# Analyst asking questions*     sections: Annotated\[list, operator.add\] *\# Send() API key*     introduction: str *\# Introduction for the final report*     content: str *\# Content for the final report*     conclusion: str *\# Conclusion for the final report*     final\_report: str *\# Final report*  from langgraph.types import Send *\# updated in 1.0* def initiate\_all\_interviews(state: ResearchGraphState):     """ This is the "map" step where we run each interview sub-graph using Send API """         *\# Check if human feedback*     human\_analyst\_feedback\=state.get('human\_analyst\_feedback')     if human\_analyst\_feedback:         *\# Return to create\_analysts*         return "create\_analysts"     *\# Otherwise kick off interviews in parallel via Send() API*     else:         topic \= state\["topic"\]         return \[Send("conduct\_interview", {"analyst": analyst,                                            "messages": \[HumanMessage(                                                content\=f"So you said you were writing an article on {topic}?"                                            )                                                        \]}) for analyst in state\["analysts"\]\] report\_writer\_instructions \= """You are a technical writer creating a report on this overall topic:  {topic}      You have a team of analysts. Each analyst has done two things:  1\. They conducted an interview with an expert on a specific sub-topic. 2\. They write up their finding into a memo. Your task:  1\. You will be given a collection of memos from your analysts. 2\. Think carefully about the insights from each memo. 3\. Consolidate these into a crisp overall summary that ties together the central ideas from all of the memos.  4\. Summarize the central points in each memo into a cohesive single narrative. To format your report:   1\. Use markdown formatting.  2\. Include no pre-amble for the report. 3\. Use no sub-heading.  4\. Start your report with a single title header: \#\# Insights 5\. Do not mention any analyst names in your report. 6\. Preserve any citations in the memos, which will be annotated in brackets, for example \[1\] or \[2\]. 7\. Create a final, consolidated list of sources and add to a Sources section with the \`\#\# Sources\` header. 8\. List your sources in order and do not repeat. \[1\] Source 1 \[2\] Source 2 Here are the memos from your analysts to build your report from:  {context}""" def write\_report(state: ResearchGraphState):     *\# Full set of sections*     sections \= state\["sections"\]     topic \= state\["topic"\]     *\# Concat all sections together*     formatted\_str\_sections \= "\\n\\n".join(\[f"{section}" for section in sections\])          *\# Summarize the sections into a final report*     system\_message \= report\_writer\_instructions.format(topic\=topic, context\=formatted\_str\_sections)         report \= llm.invoke(\[SystemMessage(content\=system\_message)\]\+\[HumanMessage(content\=f"Write a report based upon these memos.")\])      return {"content": report.content} intro\_conclusion\_instructions \= """You are a technical writer finishing a report on {topic} You will be given all of the sections of the report. You job is to write a crisp and compelling introduction or conclusion section. The user will instruct you whether to write the introduction or conclusion. Include no pre-amble for either section. Target around 100 words, crisply previewing (for introduction) or recapping (for conclusion) all of the sections of the report. Use markdown formatting.  For your introduction, create a compelling title and use the \# header for the title. For your introduction, use \#\# Introduction as the section header.  For your conclusion, use \#\# Conclusion as the section header. Here are the sections to reflect on for writing: {formatted\_str\_sections}""" def write\_introduction(state: ResearchGraphState):     *\# Full set of sections*     sections \= state\["sections"\]     topic \= state\["topic"\]     *\# Concat all sections together*     formatted\_str\_sections \= "\\n\\n".join(\[f"{section}" for section in sections\])          *\# Summarize the sections into a final report*          instructions \= intro\_conclusion\_instructions.format(topic\=topic, formatted\_str\_sections\=formatted\_str\_sections)         intro \= llm.invoke(\[instructions\]\+\[HumanMessage(content\=f"Write the report introduction")\])      return {"introduction": intro.content} def write\_conclusion(state: ResearchGraphState):     *\# Full set of sections*     sections \= state\["sections"\]     topic \= state\["topic"\]     *\# Concat all sections together*     formatted\_str\_sections \= "\\n\\n".join(\[f"{section}" for section in sections\])          *\# Summarize the sections into a final report*          instructions \= intro\_conclusion\_instructions.format(topic\=topic, formatted\_str\_sections\=formatted\_str\_sections)         conclusion \= llm.invoke(\[instructions\]\+\[HumanMessage(content\=f"Write the report conclusion")\])      return {"conclusion": conclusion.content} def finalize\_report(state: ResearchGraphState):     """ The is the "reduce" step where we gather all the sections, combine them, and reflect on them to write the intro/conclusion """     *\# Save full final report*     content \= state\["content"\]     if content.startswith("\#\# Insights"):         content \= content.strip("\#\# Insights")     if "\#\# Sources" in content:         try:             content, sources \= content.split("\\n\#\# Sources\\n")         except:             sources \= None     else:         sources \= None     final\_report \= state\["introduction"\] \+ "\\n\\n---\\n\\n" \+ content \+ "\\n\\n---\\n\\n" \+ state\["conclusion"\]     if sources is not None:         final\_report \+= "\\n\\n\#\# Sources\\n" \+ sources     return {"final\_report": final\_report} *\# Add nodes and edges*  builder \= StateGraph(ResearchGraphState) builder.add\_node("create\_analysts", create\_analysts) builder.add\_node("human\_feedback", human\_feedback) builder.add\_node("conduct\_interview", interview\_builder.compile()) builder.add\_node("write\_report",write\_report) builder.add\_node("write\_introduction",write\_introduction) builder.add\_node("write\_conclusion",write\_conclusion) builder.add\_node("finalize\_report",finalize\_report) *\# Logic* builder.add\_edge(START, "create\_analysts") builder.add\_edge("create\_analysts", "human\_feedback") builder.add\_conditional\_edges("human\_feedback", initiate\_all\_interviews, \["create\_analysts", "conduct\_interview"\]) builder.add\_edge("conduct\_interview", "write\_report") builder.add\_edge("conduct\_interview", "write\_introduction") builder.add\_edge("conduct\_interview", "write\_conclusion") builder.add\_edge(\["write\_conclusion", "write\_report", "write\_introduction"\], "finalize\_report") builder.add\_edge("finalize\_report", END) *\# Compile* memory \= MemorySaver() graph \= builder.compile(interrupt\_before\=\['human\_feedback'\], checkpointer\=memory) display(Image(graph.get\_graph(xray\=1).draw\_mermaid\_png()))  |
| :---- |

# project design

## Design

### Manager (Planning)

- creates a set of Analyst Personas (each being assigned a specific sub-topic to investigate)  
- before spending tokens on research, the graph interrupts

### Interview Phase

- each analyst is a sub-graph  
- each analyst asks question to an AI Expert  
- chat history stays inside the sub-graph, while returning the final insights 

### Execution Flow

- \[MAP\] launch all analyst sub-graphs simultaneously via Send()  
- \[REDUCE\] results are funneled into a final Writer Node  
- combine all insights into a context window

## Demo Flow

1\. user provides one topic  
2\. system assigned 5 sub-topic/theme to 5 analyst  
3\. Human-in-the-Loop: User approves/edits the 5 analysts

4\. Interview Section (each analyst conduct one)  
a) analyst ask a question to Expert AI (generate question)  
b) llm generate query for web-search/retrieval \=\> web-search  
b) llm generate query for wiki-search \=\> wiki-search  
c) Expert AI generate answer (base on analyst question, provided source)  
d) write section (base on conversation, source)

5\. Report-writing (in parallel)  
a) write Introduction  
a) write Report (Took 5 analyst's section as context)  
a) write Conclusion   
b) combine \[Introduction \+ Report \+ Conclusion\], deduplicate citations

![graph diagram: __start__ → create_analysts ↔ human_feedback (interrupt=before) → conduct_interview subgraph (ask_question → search_web/search_wikipedia → answer_question → save_interview → write_section) → write_conclusion/write_introduction/write_report → finalize_report → __end__][image216]

[image216]: ../images/image216.png
