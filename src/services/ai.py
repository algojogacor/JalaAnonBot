import os
import json
import logging
import aiohttp
from vertexai.generative_models import GenerativeModel
import vertexai
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

_is_initialized = False

def _init_vertex():
    global _is_initialized
    if not _is_initialized:
        project_id = os.getenv("GOOGLE_CLOUD_PROJECT", "kingclipping")
        location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-east5")
        vertexai.init(project=project_id, location=location)
        _is_initialized = True

async def _call_deepseek_fallback(prompt: str) -> Optional[str]:
    """
    Fallback HTTP request using aiohttp to DeepSeek API.
    """
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        logger.error("DeepSeek fallback triggered, but DEEPSEEK_API_KEY environment variable is not set.")
        return None
        
    url = "https://api.deepseek.com/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }
    payload = {
        "model": "deepseek-v4-flash",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.2
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers, timeout=10) as response:
                if response.status == 200:
                    result = await response.json()
                    choices = result.get("choices", [])
                    if choices:
                        return choices[0].get("message", {}).get("content", "").strip()
                else:
                    err_body = await response.text()
                    logger.error(f"DeepSeek API returned error status {response.status}: {err_body}")
    except Exception as e:
        logger.error(f"Exception during DeepSeek fallback API call: {e}")
    return None

async def extract_profile_data(age: str, gender: str, hobbies: str, bio: str) -> Optional[Dict[str, Any]]:
    """
    Call Gemini API to extract and structure the user's data into JSON.
    Expected to clean up and structure the hobbies and interests.
    """
    _init_vertex()
    
    prompt = f"""
    You are an AI assistant helping to structure user profile data for a matchmaking bot.
    You will receive raw inputs from a user. Please extract and structure this into a clean JSON format.
    
    Raw inputs:
    - Age: {age}
    - Gender: {gender}
    - Hobbies: {hobbies}
    - Bio: {bio}
    
    Format the output as a valid JSON object with EXACTLY these keys:
    - "age": integer (extracted from the age input)
    - "gender": string (e.g., "Male", "Female", "Other" based on input)
    - "hobbies": string (a clean, comma-separated list of their hobbies)
    - "interests": string (infer their general interests or dating preferences based on their bio/hobbies, as a comma-separated list)
    - "bio": string (a clean, corrected version of their bio, fixing obvious typos but keeping their voice)
    
    Return ONLY the raw JSON object, without any markdown formatting, backticks, or extra text.
    """
    
    text_response = None
    try:
        model = GenerativeModel("gemini-2.5-flash")
        response = await model.generate_content_async(prompt)
        text_response = response.text.strip()
    except Exception as e:
        logger.error(f"Error calling Gemini API for profile extraction: {e}. Falling back to DeepSeek...")
        text_response = await _call_deepseek_fallback(prompt)
        
    if not text_response:
        return None
        
    try:
        # Clean up possible markdown code blocks if the model ignored instructions
        if text_response.startswith("```json"):
            text_response = text_response[7:]
        if text_response.startswith("```"):
            text_response = text_response[3:]
        if text_response.endswith("```"):
            text_response = text_response[:-3]
            
        return json.loads(text_response.strip())
    except Exception as e:
        logger.error(f"Failed to parse profile JSON response: {e}. Text response: {text_response}")
        return None

async def generate_wingman_prompt(chat_log: str) -> str:
    """
    Call Gemini API to generate an icebreaker or witty roast 
    based on the current chat log due to silence.
    """
    _init_vertex()
    
    prompt = f"""
    You are the "AI Wingman" for an anonymous chat matchmaking bot.
    Two users have been matched but the conversation has died down or stopped completely.
    
    Here are the last 10 messages of their conversation (oldest to newest):
    {chat_log if chat_log else "(No messages sent yet. They matched but haven't started talking!)"}
    
    Your task:
    Generate a SINGLE witty, funny, engaging, or lightly roasting message to restart the conversation.
    If they haven't spoken at all, roast them for being shy.
    If a topic died, find a related, interesting question.
    
    Keep it short (max 2 sentences).
    Do NOT use emojis excessively.
    Respond ONLY with the message you want to send. No quotes, no intro text.
    """
    
    try:
        model = GenerativeModel("gemini-2.5-flash")
        response = await model.generate_content_async(prompt)
        return response.text.strip()
    except Exception as e:
        logger.error(f"Error calling Vertex AI for Wingman generation: {e}. Falling back to DeepSeek...")
        try:
            fallback_res = await _call_deepseek_fallback(prompt)
            if fallback_res:
                return fallback_res
        except Exception as fe:
            logger.error(f"DeepSeek fallback failed for Wingman generation: {fe}")
        return "Hey you two, the silence is deafening. Time to say something!"

async def analyze_chat_log(chat_log: str) -> str:
    """
    Call Gemini API to analyze a chat log for the Ghosting Insurance feature.
    Provides reasons for silence, topics discussed, and actionable tips.
    """
    _init_vertex()
    
    prompt = f"""
    You are an expert dating and conversation analyst for an anonymous matchmaking bot.
    A chat session just ended abruptly or went cold. Read the following chat log and provide:
    1. Why the conversation might have gone cold or ended.
    2. What main topics were discussed.
    3. One actionable tip for the user for their next chat.
    
    Chat Log:
    {chat_log}
    
    Format your response in clean HTML suitable for Telegram. 
    Use <b> for bold, <i> for italics, and bullet points where appropriate.
    Do NOT use markdown wrappers like ```html. Just return the raw HTML content.
    """
    
    text_response = None
    try:
        model = GenerativeModel("gemini-2.5-flash")
        response = await model.generate_content_async(prompt)
        text_response = response.text.strip()
    except Exception as e:
        logger.error(f"Error calling Gemini API for Ghosting Insurance: {e}. Falling back to DeepSeek...")
        try:
            text_response = await _call_deepseek_fallback(prompt)
        except Exception as fe:
            logger.error(f"DeepSeek fallback failed for Ghosting Insurance: {fe}")
            
    if not text_response:
        return "<b>Analysis Failed</b>\nWe couldn't analyze the chat at this time. Please try again later."
        
    # Clean up possible markdown code blocks
    if text_response.startswith("```html"):
        text_response = text_response[7:]
    if text_response.startswith("```"):
        text_response = text_response[3:]
    if text_response.endswith("```"):
        text_response = text_response[:-3]
        
    return text_response.strip()
