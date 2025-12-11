import json
import asyncio
import httpx
from groq import Groq
from backend.config import (
    GROQ_API_KEY, 
    MODEL_OUTLINE_1, MODEL_OUTLINE_2, MODEL_OUTLINE_3, MODEL_OUTLINE_4,
    MODEL_AGGREGATOR, MODEL_WRITER_SIMPLE, MODEL_WRITER_MEDIUM, MODEL_WRITER_COMPLEX,
    MODEL_INTRO_WRITER, MODEL_CONCLUSION_WRITER, MODEL_SUMMARY_WRITER, MODEL_MERGER
)
from backend.state import ResearchState
from backend.tools import perform_search, scrape_url, index_documents, query_vector_db

# Create Groq client with SSL verification disabled for corporate environments
http_client = httpx.Client(verify=False)
client = Groq(api_key=GROQ_API_KEY, http_client=http_client)

# Fallback model in case the "future" models don't exist
FALLBACK_MODEL = "llama-3.3-70b-versatile"

# Helper to call LLM safely with fallback
async def call_llm(model: str, messages: list, json_mode: bool = False):
    try:
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model=model,
            messages=messages,
            response_format={"type": "json_object"} if json_mode else None,
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Error calling {model}: {e}")
        # Check for model not found error (usually 404 or specific message)
        if "model" in str(e).lower() or "not found" in str(e).lower():
            print(f"Falling back to {FALLBACK_MODEL}...")
            try:
                response = await asyncio.to_thread(
                    client.chat.completions.create,
                    model=FALLBACK_MODEL,
                    messages=messages,
                    response_format={"type": "json_object"} if json_mode else None,
                    temperature=0.7
                )
                return response.choices[0].message.content
            except Exception as e2:
                print(f"Fallback failed: {e2}")
        return None

# --- Node Functions ---

async def generate_outline_1(state: ResearchState):
    return await _generate_outline_generic(state, MODEL_OUTLINE_1, "Draft 1")

async def generate_outline_2(state: ResearchState):
    return await _generate_outline_generic(state, MODEL_OUTLINE_2, "Draft 2")

async def generate_outline_3(state: ResearchState):
    return await _generate_outline_generic(state, MODEL_OUTLINE_3, "Draft 3")

async def generate_outline_4(state: ResearchState):
    return await _generate_outline_generic(state, MODEL_OUTLINE_4, "Draft 4")

async def _generate_outline_generic(state: ResearchState, model: str, name: str):
    topic = state["topic"]
    prompt = f"""
    You are an expert researcher. Generate a comprehensive research outline for the topic: "{topic}".
    
    Return a JSON object with the following structure:
    {{
        "outline": [
            {{"section_title": "Title", "description": "Brief description of what to cover"}}
        ],
        "suggested_keywords": ["keyword1", "keyword2"],
        "section_notes": {{ "section_title": "Notes/Angle to take" }}
    }}
    """
    
    content = await call_llm(model, [{"role": "user", "content": prompt}], json_mode=True)
    if content:
        try:
            data = json.loads(content)
            # Tag the source
            data["source_model"] = model
            data["draft_name"] = name
            return {"outlines": [data]}
        except json.JSONDecodeError:
            print(f"Failed to parse JSON from {model}")
    return {"outlines": []}

async def aggregate_outlines(state: ResearchState):
    outlines_data = state.get("outlines", [])
    topic = state["topic"]
    
    # Prepare context
    context = ""
    all_keywords = set()
    for draft in outlines_data:
        context += f"--- DRAFT ({draft.get('source_model')}) ---\n"
        context += json.dumps(draft.get("outline", []), indent=2) + "\n"
        context += f"Notes: {json.dumps(draft.get('section_notes', {}))}\n\n"
        for k in draft.get("suggested_keywords", []):
            all_keywords.add(k)
            
    prompt = f"""
    You are the Master Planner. I have gathered {len(outlines_data)} different research outlines for the topic "{topic}".
    Your job is to merge them into a single, definitive, high-quality research outline.
    
    You must also assign a "complexity" level to each section: "simple", "medium", or "complex".
    
    Return a JSON object:
    {{
        "final_outline": [
            {{"section_title": "...", "description": "...", "complexity": "..."}}
        ],
        "final_keywords": ["list", "of", "best", "search", "keywords"]
    }}
    
    Input Outlines:
    {context}
    """
    
    content = await call_llm(MODEL_AGGREGATOR, [{"role": "user", "content": prompt}], json_mode=True)
    if content:
        try:
            data = json.loads(content)
            return {
                "aggregated_outline": data,
                "keywords": data.get("final_keywords", list(all_keywords))
            }
        except:
            print("Failed to parse aggregated outline")
    # Fallback if aggregation fails
    return {"aggregated_outline": {"final_outline": []}, "keywords": []}

async def perform_research_search(state: ResearchState):
    keywords = state.get("keywords", [])
    # Use up to 10 keywords for comprehensive search
    keywords = keywords[:10]
    
    # Search with 10 results per keyword = up to 100 total results
    results = await perform_search(keywords, max_results=10)
    print(f"Found {len(results)} unique search results")
    return {"search_results": results}

async def scrape_and_index(state: ResearchState):
    results = state.get("search_results", [])
    run_id = state.get("run_id")
    
    # Scrape up to 50 URLs for comprehensive context
    urls = [r["url"] for r in results][:50]
    print(f"Scraping {len(urls)} URLs...")
    
    # Scrape in batches to avoid overwhelming the network
    batch_size = 10
    scraped_docs = []
    for i in range(0, len(urls), batch_size):
        batch_urls = urls[i:i+batch_size]
        tasks = [scrape_url(url) for url in batch_urls]
        batch_results = await asyncio.gather(*tasks)
        scraped_docs.extend(batch_results)
        print(f"Scraped batch {i//batch_size + 1}/{(len(urls) + batch_size - 1)//batch_size}")
    
    # Filter None
    valid_docs = [d for d in scraped_docs if d]
    print(f"Successfully scraped {len(valid_docs)} pages out of {len(urls)} attempted")
    
    # Index
    await asyncio.to_thread(index_documents, valid_docs, run_id)
    
    return {"scraped_content": valid_docs}

async def write_sections_parallel(state: ResearchState):
    aggregated = state.get("aggregated_outline", {})
    outline = aggregated.get("final_outline", [])
    run_id = state.get("run_id")
    topic = state["topic"]
    
    async def write_one_section(section, section_index, total_sections):
        title = section["section_title"]
        desc = section["description"]
        complexity = section.get("complexity", "medium").lower()
        
        # 1. Retrieve context
        query = f"{title}: {desc}"
        context_chunks = await asyncio.to_thread(query_vector_db, query, run_id)
        context_str = "\n\n".join(context_chunks) if context_chunks else ""
        
        # 2. Select Model
        if complexity == "simple":
            model = MODEL_WRITER_SIMPLE
        elif complexity == "medium":
            model = MODEL_WRITER_MEDIUM
        else:
            model = MODEL_WRITER_COMPLEX
            
        # 3. Prompt - Clear instructions to avoid duplicate intro/conclusion
        context_instruction = f"""Research context from web sources:

{context_str}

""" if context_str else ""
        
        prompt = f"""Write ONLY the content for section "{title}" of a research report on "{topic}".

Section description: {desc}

{context_instruction}
CRITICAL INSTRUCTIONS:
- Write 300-500 words of substantive content
- Do NOT write an introduction or conclusion for this section
- Do NOT include the section title/heading (it will be added separately)
- Do NOT start with phrases like "This section explores..." or "In this section..."
- Jump directly into the actual content and analysis
- Use paragraphs, bullet points, or numbered lists as appropriate
- Be specific with examples, data, and details
- End naturally without summarizing or concluding

Start writing the content directly:"""
        
        content = await call_llm(model, [{"role": "user", "content": prompt}])
        
        # Clean up the response - remove any accidental headings
        if content:
            lines = content.strip().split('\n')
            cleaned_lines = []
            for line in lines:
                # Skip lines that look like section headers matching the title
                if line.strip().startswith('#') and title.lower() in line.lower():
                    continue
                # Skip common intro phrases at the start
                if not cleaned_lines and line.strip().lower().startswith(('this section', 'in this section', 'here we', 'this part')):
                    continue
                cleaned_lines.append(line)
            content = '\n'.join(cleaned_lines).strip()
        
        return title, content if content else "[Content generation failed]"

    tasks = [write_one_section(sec, i, len(outline)) for i, sec in enumerate(outline)]
    results = await asyncio.gather(*tasks)
    
    # Combine into dict
    sections_map = {title: content for title, content in results}
    return {"sections": sections_map}

async def compile_final_report(state: ResearchState):
    """
    Multi-model report compilation: Each major part is written by a dedicated model,
    then stitched together for a comprehensive final report.
    """
    sections = state.get("sections", {})
    aggregated = state.get("aggregated_outline", {})
    outline = aggregated.get("final_outline", [])
    topic = state["topic"]
    
    # Prepare section titles and content for context
    section_titles = [item["section_title"] for item in outline]
    sections_preview = "\n".join([f"- {title}" for title in section_titles])
    
    # Prepare body sections
    body_content = ""
    for item in outline:
        title = item["section_title"]
        content = sections.get(title, "[Content pending]")
        body_content += f"## {title}\n\n{content}\n\n"
    
    # === PARALLEL GENERATION OF REPORT PARTS ===
    
    async def generate_executive_summary():
        prompt = f"""You are an expert researcher. Write an Executive Summary for a research report on "{topic}".

The report covers these sections:
{sections_preview}

Here's a preview of the content:
{body_content[:4000]}

Write a compelling 2-3 paragraph executive summary (200-300 words) that:
1. Highlights the key findings and insights
2. Explains why this topic matters
3. Previews the main conclusions

Write in a professional, engaging tone. Output ONLY the summary text, no headings."""
        return await call_llm(MODEL_SUMMARY_WRITER, [{"role": "user", "content": prompt}])
    
    async def generate_introduction():
        prompt = f"""You are an expert researcher. Write a comprehensive Introduction for a research report on "{topic}".

The report will cover these sections:
{sections_preview}

Write a detailed introduction (400-500 words) that:
1. Provides background and context on the topic
2. Explains the significance and relevance of this research
3. Defines key terms and concepts
4. States the objectives of this report
5. Provides a roadmap of what the reader will learn

Write in an academic but accessible tone. Output ONLY the introduction text, no heading."""
        return await call_llm(MODEL_INTRO_WRITER, [{"role": "user", "content": prompt}])
    
    async def generate_conclusion():
        prompt = f"""You are an expert researcher. Write a comprehensive Conclusion for a research report on "{topic}".

The report covered these sections:
{sections_preview}

Here's the content that was covered:
{body_content[:8000]}

Write a detailed conclusion (400-500 words) that:
1. Summarizes the key findings from each section
2. Synthesizes insights across sections
3. Discusses practical implications and applications
4. Identifies limitations or areas for future research
5. Provides actionable recommendations
6. Ends with a forward-looking statement

Write in an academic but accessible tone. Output ONLY the conclusion text, no heading."""
        return await call_llm(MODEL_CONCLUSION_WRITER, [{"role": "user", "content": prompt}])
    
    async def generate_references():
        prompt = f"""Based on a research report about "{topic}" covering these topics:
{sections_preview}

Generate a realistic References/Bibliography section with 8-12 academic-style citations.
Include a mix of:
- Recent journal articles (2020-2024)
- Books from reputable publishers
- Conference papers
- Credible online sources

Format each reference in APA style. Output ONLY the references, no heading."""
        return await call_llm(MODEL_WRITER_SIMPLE, [{"role": "user", "content": prompt}])
    
    # Run all generations in parallel
    print("Generating report parts in parallel...")
    exec_summary, introduction, conclusion, references = await asyncio.gather(
        generate_executive_summary(),
        generate_introduction(),
        generate_conclusion(),
        generate_references()
    )
    
    # === CLEAN UP LLM OUTPUTS ===
    def clean_section(text, remove_heading=None):
        """Remove accidental headings and clean up text."""
        if not text:
            return ""
        lines = text.strip().split('\n')
        cleaned = []
        for line in lines:
            # Skip markdown headings that match what we're adding
            if line.strip().startswith('#'):
                lower_line = line.lower()
                if any(h in lower_line for h in ['executive summary', 'introduction', 'conclusion', 'references', 'bibliography']):
                    continue
                if remove_heading and remove_heading.lower() in lower_line:
                    continue
            cleaned.append(line)
        return '\n'.join(cleaned).strip()
    
    exec_summary = clean_section(exec_summary)
    introduction = clean_section(introduction)
    conclusion = clean_section(conclusion)
    references = clean_section(references)
    
    # Clean body content - remove any duplicate headings
    clean_body = ""
    for item in outline:
        title = item["section_title"]
        content = sections.get(title, "")
        if content:
            content = clean_section(content, remove_heading=title)
        clean_body += f"## {title}\n\n{content}\n\n"
    
    # === ASSEMBLE THE FINAL REPORT ===
    
    # Build table of contents
    toc_items = ["Executive Summary", "Introduction"] + section_titles + ["Conclusion", "References"]
    toc = "## Table of Contents\n\n"
    for i, item in enumerate(toc_items, start=1):
        anchor = item.lower().replace(" ", "-").replace(":", "").replace(",", "")
        toc += f"{i}. [{item}](#{anchor})\n"
    
    # Assemble final report - clean structure
    final_report = f"""# {topic}

{toc}

---

## Executive Summary

{exec_summary or "This report provides a comprehensive analysis of " + topic + "."}

---

## Introduction

{introduction or "This research explores the key aspects of " + topic + "."}

---

{clean_body}
## Conclusion

{conclusion or "This research has examined the key aspects of " + topic + "."}

---

## References

{references or "References not available."}

---

*Report generated by AI Autonomous Researcher*
"""
    
    return {"final_report": final_report, "status": "completed"}
