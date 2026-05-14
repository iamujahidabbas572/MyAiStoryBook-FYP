# backend/model_config.py
"""
CENTRALIZED MODEL CONFIGURATION
================================
Change any model name here and it will be used by the corresponding agent.
All agents import from this file instead of hardcoding model names.

To switch models, simply replace the string value for any agent below.
Example model names: "llama3.1:8b-instruct-q8_0", "mistral-nemo:12b", "gemma2:9b", etc.
"""

# ============================================
# LLM MODELS (Ollama)
# ============================================

PROMPT_AGENT_MODEL = "mistral-nemo:12b"            # PromptAgent: classifies & enhances user prompts
WRITER_AGENT_MODEL = "mistral-nemo:12b"            # WriterAgent: generates structured story JSON
CHATBOT_AGENT_MODEL = "mistral-nemo:12b"           # ChatbotAgent: character impersonation chatbot
IDEA_WORKSHOP_AGENT_MODEL = "mistral-nemo:12b"     # IdeaWorkshopAgent: story brainstorming assistant
DIRECTOR_AGENT_MODEL = "mistral-nemo:12b"          # DirectorAgent: orchestrates the pipeline (passes to sub-agents)
STORY_AGENT_MODEL = "mistral-nemo:12b"             # StoryAgent: facade for DirectorAgent
IMAGE_PROMPT_CONDENSER_MODEL = "mistral-nemo:12b"  # Condenses long scene descriptions into short SD prompts (main.py + personalized agent)
CHARACTER_COUNT_JUDGE_MODEL = "mistral-nemo:12b"   # LLM judge for counting characters in scenes (personalized agent)
VISION_AGENT_MODEL = "llava:7b"                    # Vision model for extracting user's hair/skin/glasses features
ENABLE_VISION_FEATURES = True                      # Toggle to turn Llava vision processing ON/OFF globally

# ============================================
# IMAGE GENERATION
# ============================================

WEBUI_URL = "http://127.0.0.1:7861"                        # Stable Diffusion WebUI API URL
WEBUI_SD_MODEL_CHECKPOINT = "dreamshaper_8.safetensors"    # Stable Diffusion model checkpoint to use via WebUI API
SD_CHECKPOINT_PATH = "backend/pretrained/dreamshaper_8.safetensors"  # Local SD model path (for diffusers ImageAgent fallback)
LORA_NAME = "ip-adapter-faceid-plusv2_sd15_lora"            # LoRA for IP-Adapter FaceID face consistency
IP_ADAPTER_BASE_MODEL = "SG161222/Realistic_Vision_V4.0_noVAE" # Used by ip_adapter_downloader
IP_ADAPTER_IMAGE_ENCODER = "openai/clip-vit-large-patch14" # Used by ip_adapter_downloader

# ============================================
# EVALUATION MODELS
# ============================================

EVAL_CLIP_MODEL = "openai/clip-vit-base-patch32"           # Used by EvaluationManager for image-text similarity
EVAL_SENTENCE_MODEL = "all-MiniLM-L6-v2"                   # Used by EvaluationManager for text coherence

# ============================================
# TTS / STT
# ============================================

TTS_DEFAULT_VOICE = "female"                       # Default TTS voice: "female" or "male"
STT_WHISPER_MODEL_SIZE = "base"                    # Whisper model size: "tiny", "base", "small", "medium", "large"
