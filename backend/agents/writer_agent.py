import json
import subprocess

from backend.utils.text_sanitizer import strip_ansi
from typing import Dict, Any, Tuple, Optional

from backend.models.story_schema import Story
from backend.model_config import WRITER_AGENT_MODEL


class WriterAgent:
    """
    WriterAgent
    - Calls Ollama to produce a structured story JSON.
    - Ensures short, visual `image_description` prompts for compatibility with CLIP (≤77 tokens).
    - Validates with Story pydantic model.
    """

    def __init__(
        self,
        llm_model: str = WRITER_AGENT_MODEL,
        max_retries: int = 2,
        max_scenes: Optional[int] = 3,
        genre: str = "Fantasy",
    ):
        self.llm_model = llm_model
        self.max_retries = max_retries
        self.max_scenes = max_scenes
        self.genre = genre

    def _ask_ollama(self, prompt: str) -> str:
        """Run `ollama run <model>` and return stdout as text."""
        try:
            proc = subprocess.run(
                ["ollama", "run", self.llm_model],
                input=prompt.encode("utf-8"),
                capture_output=True,
                check=False,
                timeout=120,  # CRITICAL: Prevent infinite hangs (story takes longer than prompts)
            )
            if proc.returncode != 0:
                err = proc.stderr.decode("utf-8").strip()
                raise RuntimeError(f"Ollama failed with error ({proc.returncode}): {err}")
            return strip_ansi(proc.stdout.decode("utf-8")).strip()
        except subprocess.TimeoutExpired:
            raise RuntimeError("Ollama process timed out after 120 seconds")

    @staticmethod
    def _sanitize_json(raw: str) -> str:
        """
        Fix bare control characters that Ollama word-wraps into JSON
        string values.  Control characters (0x00-0x1F) are illegal inside
        JSON strings and cause json.loads() to raise
        'Invalid control character'.

        Strategy: walk the raw text character-by-character, tracking whether
        we are currently inside a JSON string literal.  Any control character
        found *inside* a string is replaced with a space.  \n/\r *outside* a
        string (real JSON structural whitespace) are left untouched.
        """
        import re

        # First strip any markdown code fences the model might have added
        raw = raw.strip()
        # Strip ```json ... ``` or ``` ... ```
        raw = re.sub(r'^```[a-zA-Z]*\s*', '', raw)
        raw = re.sub(r'```\s*$', '', raw)
        raw = raw.strip()

        result = []
        in_string = False
        escape_next = False

        for ch in raw:
            if escape_next:
                result.append(ch)
                escape_next = False
                continue

            if ch == '\\' and in_string:
                result.append(ch)
                escape_next = True
                continue

            if ch == '"':
                in_string = not in_string
                result.append(ch)
                continue

            # Replace ANY bare control character inside string literals
            # (\x00-\x1F includes \t, \n, \r, form-feed, backspace, etc.)
            if in_string and ord(ch) < 0x20:
                result.append(' ')
                continue

            result.append(ch)

        return ''.join(result)

    def _build_system_prompt(self, max_scenes: int, genre: str) -> str:
        # Define story structure based on page count (Optimized for 3-4 pages)
        if max_scenes == 3:
            structure = "Scene 1: Beginning (introduction), Scene 2: Climax (main conflict/action), Scene 3: Ending (resolution)"
        else:  # Default to 4 pages (or fallback)
            structure = "Scene 1: Beginning (introduction), Scene 2: Rising Action, Scene 3: Climax (peak conflict), Scene 4: Ending (resolution)"
        
        return f"""
You are a professional children's story writer and illustrator prompt designer.

Your task:
Generate a COMPLETE story as a **VALID JSON object** using the following schema:

{{
  "title": "<string>",
  "setting": "<string>",
  "characters": ["name1","name2"],
  "scenes": [
    {{
      "scene_number": 1,
      "text": "<string - full page paragraph>",
      "image_description": "<short, vivid visual prompt for AI image generation>"
    }}
  ]
}}

Rules:
- **GENRE**: Write the story in the **{genre}** genre. Make sure the tone, themes, and style match this genre.
- Limit scenes to EXACTLY {max_scenes} scenes (one scene per page).
- **STORY STRUCTURE** (CRITICAL): Follow this exact structure for {max_scenes} pages:
  {structure}
  
- **Beginning**: Introduce characters, setting, and initial situation
- **Climax**: The most exciting/important moment with the main conflict or challenge
- **Ending**: Resolve the story with a satisfying conclusion
- **AGE-APPROPRIATE**: The story MUST be wholesome and suitable for young children. Strictly NO romance, kissing, dating, violence, or scary themes.

- **IMPORTANT**: Each scene's "text" MUST be a FULL PAGE of content - at least 8-12 sentences long (150-200 words per scene). Include rich descriptions, character emotions, dialogue, and engaging storytelling. Make each page feel complete and immersive for children ages 7-10.
- Each scene's "image_description" must be a **single short descriptive phrase (max 15 words)** focusing on visual elements only:
  ✅ Describe what should appear visually (characters, actions, setting, emotions, colors).
  🚫 Do NOT include inner thoughts, dialogue, or long storytelling.
  🚫 Do NOT exceed one concise sentence.
- Example of a good image_description:
  - "Two boys building a small treehouse under bright sunlight, surrounded by green leaves and laughter"
  - "A happy dog and a child playing hide and seek behind a large oak tree"
- Output ONLY valid JSON. No markdown, no commentary, no backticks.
"""

    def generate_story(self, enhanced_prompt: str) -> Tuple[Dict[str, Any], str]:
        """Generate story JSON using Ollama and validate via Story model."""
        last_raw = ""
        for attempt in range(1, self.max_retries + 1):
            try:
                system_prompt = self._build_system_prompt(self.max_scenes or 3, self.genre)
                full_prompt = (
                    f"{system_prompt}\nUser prompt: {enhanced_prompt}\n\nRespond with JSON only."
                )
                raw = self._ask_ollama(full_prompt)
                last_raw = raw

                # Sanitize bare newlines inside string values and strip
                # markdown fences before parsing
                raw = self._sanitize_json(raw)

                story_dict = json.loads(raw, strict=False)

                # Truncate excessive scenes if needed
                if self.max_scenes and "scenes" in story_dict:
                    story_dict["scenes"] = story_dict["scenes"][: self.max_scenes]

                # Safety filter: truncate overly long image prompts
                for scene in story_dict.get("scenes", []):
                    if "image_description" in scene and isinstance(scene["image_description"], str):
                        words = scene["image_description"].split()
                        if len(words) > 20:
                            scene["image_description"] = " ".join(words[:20])

                # Validate schema
                _ = Story(**story_dict)

                return story_dict, f"Story generated ✅ ({len(story_dict.get('scenes', []))} scenes)"

            except Exception as e:
                if attempt >= self.max_retries:
                    raise ValueError(
                        f"WriterAgent failed after {self.max_retries} attempts. "
                        f"Last raw output:\n{last_raw}\n\nError: {e}"
                    )
                # Retry if first attempt fails

        return {}, "Failed to generate story"
