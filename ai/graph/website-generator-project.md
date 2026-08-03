# Project

## **1\. The Planning Phase (The "Architect")**

Instead of jumping straight to code, the first node should be an **Architect**.

* **Node: `analyze_requirements`**  
  * Takes user details and breaks them into a `SiteMap` (Home, About, Contact) and a `DesignSystem` (Colors, Fonts, Layout style).  
* **Node: `human_review` (Interrupt)**  
  * Since a website is highly visual, the graph should stop here. You review the proposed structure and "Approve" before the AI spends tokens generating 10 pages of HTML.

## **2\. The Execution Phase (Map-Reduce)**

Once the sitemap is approved, you use the **`Send()` API** to spawn parallel developers.

* **Sub-graph: `page_developer`**  
  * **Role 1: The Coder.** Generates the HTML/JSX and CSS for a specific page (e.g., "Services" page).  
  * **Role 2: The Critic (Expert).** Checks the code for broken tags, accessibility (WCAG), and ensures it matches the `DesignSystem` from the Architect.  
  * **Logic:** They loop until the code is valid.  
    ![software development life cycle diagram，由 AI 生成][image267]  
    Shutterstock

[image267]: images/image267.png

## **3\. The Asset Phase (Parallel Tools)**

While pages are being built, you can run a separate branch for assets.

* **Node: `generate_assets`**  
  * Uses tools to generate placeholder images, favicons, or customized SVG icons based on the requirements.

## **4\. The Integration Phase (The "DevOps" Node)**

* **Node: `assemble_site` (Reduce)**  
  * Collects all HTML/CSS files from the `page_developer` sub-graphs.  
  * Ensures the navigation links between pages actually work (routing).  
  * Injects the generated assets into the correct folders.

## **5\. The Final Polish (The "QA Tester")**

* **Node: `quality_assurance`**  
  * Runs a final check on the "Complete Version."  
  * If a link is broken, it uses a **Conditional Edge** to send the project back to the `assemble_site` node for a fix.

---

### **Suggested State Schema**

For your `Jason_codespace` implementation, your state needs to track the "Filesystem" of the generated site:

Python

class WebsiteState(TypedDict):

    requirements: str

    sitemap: List\[str\] \# \["index.html", "about.html"\]

    design\_system: dict \# {"primary\_color": "\#3498db", ...}

    files: Annotated\[dict, operator.merge\] \# {"index.html": "\<html\>...\</html\>"}

    assets: List\[str\] \# List of image URLs

    is\_valid: bool

### **Why this beats a "Single Prompt" approach:**

1. **Consistency:** By having a `design_system` in the Parent State, the "About" page and "Home" page will actually look like they belong to the same company.  
2. **Scalability:** If the user wants a 20-page site, the **Map-Reduce** pattern handles it easily by spawning 20 sub-graphs in parallel.  
3. **Debugging:** If the "Contact" page fails, you don't have to regenerate the whole site—you only re-run that specific sub-graph branch.

Do you want to start by defining the **Pydantic model** for the `Architect` node so it generates a structured "Blueprint" for the site?

---

| RAG 3 Strategic Ways to use RAG in a Website Generator 1\. Component Library RAG (The "UI Specialist") Instead of letting the AI guess how to write CSS or components, you can index a specific library (like Tailwind CSS, Bootstrap, or your own custom UI kit) into a Vector DB (e.g., Pinecone, Chroma, or Milvus). The Benefit: When an agent needs to build a "Pricing Table," it queries the Vector DB for "Tailwind pricing table examples." Skill to show on CV: "Implementation of Contextual RAG for UI/UX consistency." 2\. Boilerplate & Template Retrieval Writing a package.json, a Dockerfile, or a standard index.html from scratch is a waste of tokens. The Design: Use RAG to pull the most relevant Boilerplate code based on the user's tech stack (e.g., "Next.js \+ TypeScript"). The Agent Flow: The Architect node identifies the stack $\\rightarrow$ RAG fetches the boilerplate $\\rightarrow$ Developer agents modify it. 3\. Documentation Grounding LLMs are often trained on older data. If you want your generator to use the absolute latest version of a framework (like Next.js 15 or the newest LangGraph features), the LLM won't know them. The Design: Crawl the latest documentation and store it in a Vector DB. The Flow: Before a Developer Agent writes code, it performs a "Similarity Search" on the latest docs to ensure it isn't using deprecated functions.  |
| :---- |

