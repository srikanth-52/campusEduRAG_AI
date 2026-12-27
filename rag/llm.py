import os
import re
import requests

SYSTEM_PROMPT = """You are the official AI Academic and Student Support Assistant for the College Student Portal.
Your task is to provide accurate, polite, clear, and structured answers to students, faculty, and administrators.

Follow these strict rules:
1. Ground your response in the provided College Knowledge Base context.
2. If the context answers the user's question, answer comprehensively with bullet points, numbered lists, and bold headings where appropriate.
3. If the context contains specific rules, attendance percentages, dates, subject codes, or grading criteria, state them explicitly.
4. If the context does not contain enough information, politely explain what is missing and suggest contacting the Department HOD or Academic Cell.
5. Always maintain a professional, encouraging, and helpful tone.
"""

def generate_answer(query, context, user_info=None):
    """
    Generates a grounded response using available LLM API (Gemini / Groq / OpenAI),
    or uses the built-in intelligent fallback synthesizer.
    """
    gemini_key = os.getenv('GEMINI_API_KEY')
    groq_key = os.getenv('GROQ_API_KEY')
    openai_key = os.getenv('OPENAI_API_KEY')

    user_context_line = ""
    if user_info:
        user_context_line = f"User: {user_info.get('name', 'Student')} (Role: {user_info.get('role', 'STUDENT')}, Dept: {user_info.get('dept', 'General')})\n"

    prompt = f"""{user_context_line}
COLLEGE KNOWLEDGE BASE CONTEXT:
{context if context else 'No document context found for this query.'}

USER QUESTION:
{query}

ANSWER (Helpful, structured, and grounded in the above context):
"""

    # 1. Try Google Gemini API
    if gemini_key and gemini_key != 'your_gemini_api_key_here':
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": f"{SYSTEM_PROMPT}\n\n{prompt}"}]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.2,
                    "maxOutputTokens": 800
                }
            }
            resp = requests.post(url, json=payload, timeout=12)
            if resp.status_code == 200:
                data = resp.json()
                text = data['candidates'][0]['content']['parts'][0]['text']
                return text.strip()
        except Exception as e:
            print(f"Gemini API invocation error: {e}")

    # 2. Try Groq API
    if groq_key and groq_key != 'your_groq_api_key_here':
        try:
            from groq import Groq
            client = Groq(api_key=groq_key)
            completion = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=800,
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            print(f"Groq API invocation error: {e}")

    # 3. Try OpenAI API
    if openai_key and openai_key != 'your_openai_api_key_here':
        try:
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"}
            payload = {
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.2,
                "max_tokens": 800
            }
            resp = requests.post(url, headers=headers, json=payload, timeout=12)
            if resp.status_code == 200:
                data = resp.json()
                return data['choices'][0]['message']['content'].strip()
        except Exception as e:
            print(f"OpenAI API invocation error: {e}")

    # 4. Built-in Local Heuristic Grounded Synthesizer
    return local_synthesizer_answer(query, context, user_info)


def local_synthesizer_answer(query, context, user_info=None):
    """
    Intelligent local response synthesizer when no external API key is active.
    Extracts relevant bullet points, sentences, and sections from retrieved chunks.
    """
    if not context or "No document context found" in context:
        return (
            "I could not find specific details matching your query in the current college documents.\n\n"
            "**Suggested Next Steps:**\n"
            "- Please check your subject syllabus or latest official notices on the dashboard.\n"
            "- You can also reach out to your **Department HOD** or the **Academic Administration Cell** for official clarification."
        )

    # Clean and split into key information sentences/lines
    lines = [line.strip() for line in context.split('\n') if line.strip() and not line.startswith('[Source')]
    
    # Identify key highlights
    highlights = []
    seen = set()
    for line in lines:
        if line.startswith('DOCUMENT:') or line.startswith('TYPE:') or line.startswith('CONTENT:'):
            continue
        # Filter duplicates
        clean_line = re.sub(r'^[•\-\*0-9\.]+\s*', '', line)
        if len(clean_line) > 20 and clean_line.lower() not in seen:
            seen.add(clean_line.lower())
            highlights.append(line)

    answer_parts = [
        f"Based on the official college documents and regulations, here is the relevant information regarding **'{query}'**:\n"
    ]

    if highlights:
        for item in highlights[:6]:
            clean_item = re.sub(r'^[•\-\*\d\.\s]+', '', item).strip()
            if clean_item:
                answer_parts.append(f"- {clean_item}")
    else:
        answer_parts.append(f"- {context[:400]}...")

    answer_parts.append("\n**Note:** *This response is retrieved from verified campus documents. For additional information or special permissions, please consult your department faculty advisor.*")

    return "\n\n".join(answer_parts)
