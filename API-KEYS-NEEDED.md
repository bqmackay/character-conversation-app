# API Keys Required

## 1. Anthropic Claude API (REQUIRED for Phase 1)

**What it's for:** Character extraction from books and conversation orchestration

**How to get it:**
1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new key
5. Copy the key (starts with `sk-ant-...`)

**Where to put it:** In `.env` file as `ANTHROPIC_API_KEY`

**Cost:** Pay-as-you-go pricing
- Claude Sonnet 4: $3 per million input tokens, $15 per million output tokens
- Typical book extraction: ~$0.10-0.50 per chapter depending on length
- Example: A 10-chapter book with 3 characters = ~$3-$15 total

---

## 2. ElevenLabs API (For Phase 4 - Voice Synthesis)

**What it's for:** Text-to-speech with custom character voices

**How to get it:**
1. Go to https://elevenlabs.io/
2. Sign up for an account
3. Navigate to Profile → API Keys
4. Copy your API key

**Where to put it:** In `.env` file as `ELEVENLABS_API_KEY`

**Cost:**
- Free tier: 10,000 characters/month
- Creator plan: $5/month for 30,000 characters
- For voice conversations, expect ~500-1000 characters per message

---

## 3. Replicate or fal.ai API (For Phase 2 - Character Portraits)

**What it's for:** Generating consistent character portrait images with different expressions

### Option A: Replicate (Recommended)

**How to get it:**
1. Go to https://replicate.com/
2. Sign up
3. Go to Account → API Tokens
4. Copy your token

**Where to put it:** In `.env` file as `REPLICATE_API_KEY`

**Cost:**
- Pay per prediction
- Stable Diffusion: ~$0.001-0.01 per image
- For 10 expression variants per character: ~$0.10 per character

### Option B: fal.ai

**How to get it:**
1. Go to https://fal.ai/
2. Sign up
3. Generate API key from dashboard
4. Copy your key

**Where to put it:** In `.env` file as `REPLICATE_API_KEY` (we'll use the same variable)

**Cost:** Similar to Replicate, pay-per-use model

---

## Current Phase Requirements

### ✅ Phase 1: Extraction Pipeline (CURRENT)
- **Required:** Anthropic Claude API key
- **Optional:** None

### 🔜 Phase 2: Portrait Generation (NEXT)
- **Required:** Anthropic + Replicate/fal.ai
- **Optional:** None

### 🔜 Phase 3: Conversation Engine
- **Required:** Anthropic (no new keys needed)
- **Optional:** None

### 🔜 Phase 4: Voice Synthesis
- **Required:** Anthropic + ElevenLabs
- **Optional:** None

---

## Estimated Costs for a Full Run

**Sample book (10 chapters, 3 characters):**
- Extraction (Phase 1): ~$5-10
- Portraits (Phase 2): ~$0.30 (10 expressions × 3 characters)
- Voice setup (Phase 4): $0 (one-time voice design)
- Conversation (Phase 3-4): ~$0.05-0.20 per conversation turn

**Total to fully set up a book:** ~$10-15
**Per conversation session:** ~$1-5 depending on length

---

## Getting Started Right Now

You can test Phase 1 (extraction pipeline) with just the Anthropic API key.

1. Get your Anthropic API key from https://console.anthropic.com/
2. Edit `.env` and add: `ANTHROPIC_API_KEY=sk-ant-...`
3. Run `./start-backend.sh`
4. Try the sample book in `sample-book.txt`

The other API keys can be added later as you progress through the phases.
