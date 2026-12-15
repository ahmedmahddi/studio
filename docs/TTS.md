# Narration: provider evaluation and setup

**Status: the production adapter is built and tested offline. It is blocked on a key: no
production voice has run yet.** Only the owner can create the free account it needs, and the
key was not supplied to this session.

## Requirements

Every requirement comes from the Milestone 2 brief:

- natural (neural) voice
- usable from Tunisia
- output usable commercially
- no card and no automatic billing
- an API, not a subscription UI
- timestamps for subtitles

Two further rules apply. Flite is for technical previews only. There must never be a silent
fallback to a robotic voice.

## Findings

These were researched on 2026-12-14 from the providers' own pages. *Unverified* marks anything
the official pages do not state.

| Provider | Card needed | What happens past the free quota | Free quota | Commercial output | Timestamps | Verdict |
|---|---|---|---|---|---|---|
| **Deepgram API (Aura-2)** | No | Requests are refused with HTTP 402. *Partly unverified: the 402 statement is in the Growth-plan FAQ.* | $200 credit that never expires, about 6.7M characters of Aura-2 at $0.030/1k | Yes: "you retain any right, title, and interest" in Output, but it must not be presented as human-made | None in TTS. Recovered with Deepgram STT word timings from the same credit. | **Chosen** |
| **Cloudflare Workers AI (`@cf/deepgram/aura-1`)** | No | "further operations will fail with an error". Free-plan accounts cannot pay for overage. | 10,000 neurons/day, about 7.3k characters/day with aura-1 (1,363.64 neurons per 1k characters) | Yes. You keep the rights, and Deepgram's model terms apply. | None | **Second adapter**, and the long-term option once the Deepgram credit is used up |
| Gemini API free tier (TTS models) | No | Rate-limit errors | Not published | Not prohibited, but free-tier content is used by Google and may be read by human reviewers | None | Not implemented: unpublished limits and data-use terms |
| Azure AI Speech F0 | **Yes** | Throttled | 0.5M characters/month | **No.** Product Terms: "For Customers of the paid tier TTS Service only, Customer may use the audio output … including for commercial purposes" | SDK word boundaries | **Rejected** on rights and the card. You must also move to pay-as-you-go after 30 days. |
| Google Cloud TTS | **Yes** ("You must enable billing") | Bills | n/a | n/a | n/a | Rejected |
| Amazon Polly Free plan | Mostly no | Must upgrade | Credits, but **the plan lasts only 6 months** | Reuse allowed | Yes (Speech Marks) | Rejected because of the time limit |
| IBM Watson TTS Lite | **Yes** ("Payment details are required up front") | Never bills | 10k characters/month | n/a | Yes | Rejected |
| ElevenLabs Free | No | n/a | 10k credits | **No**: the commercial licence starts at the Starter plan | n/a | Rejected |
| Hugging Face Inference | n/a | n/a | No monthly free credits | n/a | n/a | Rejected |

Sources:

- Deepgram: [pricing](https://deepgram.com/pricing), [terms](https://deepgram.com/terms),
  [Speak API](https://developers.deepgram.com/reference/text-to-speech/speak-request),
  [rate limits](https://developers.deepgram.com/reference/api-rate-limits)
- Cloudflare: [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/),
  [plans](https://developers.cloudflare.com/plans/),
  [developer-platform terms](https://www.cloudflare.com/service-specific-terms-developer-platform/)
- Azure: [Product Terms](https://www.microsoft.com/licensing/terms/productoffering/MicrosoftAzure/MCA),
  [Q&A confirming that F0 output is not cleared for commercial use](https://learn.microsoft.com/en-us/answers/questions/5805156/),
  [free account FAQ](https://azure.microsoft.com/en-us/free/free-account-faq)
- Gemini: [available regions](https://aistudio.google.com/docs/available-regions) (Tunisia is listed)
- Google Cloud TTS: [setup](https://docs.cloud.google.com/text-to-speech/docs/before-you-begin)
- Amazon Polly: [pricing](https://aws.amazon.com/polly/pricing/)
- IBM: [free tier FAQ](https://www.ibm.com/cloud/free/faq)
- ElevenLabs: [pricing](https://elevenlabs.io/pricing)
- Hugging Face: [pricing](https://huggingface.co/docs/inference-providers/pricing)

**No provider meets every constraint without a caveat.** Deepgram comes closest. These caveats
remain open:

1. **Tunisia: unverified** for Deepgram and Cloudflare. Neither publishes a country list, and
   neither signup was tried. If signup fails from Tunisia, report it. Do not use a VPN.
2. **Exhausting the Deepgram credit without a card:** the "402" behaviour is documented for the
   Growth plan only. The studio never adds a card. The production report tracks credit used
   against the $200, and the owner should keep the account card-free.
3. **AI disclosure is mandatory.** Deepgram ToS §3.5 says you must not represent output as
   human-generated, and YouTube's altered/synthetic content policy applies too. The licensing
   report adds "Narration: AI-generated voice." to the credits block.
4. **Training opt-out:** the adapter sends `mip_opt_out=true` by default. Deepgram's terms note
   that opting out can affect pricing, so check the usage page after the first run.

## How it is wired

- **Production providers** (`production = True`) are `deepgram` and `cloudflare`, in
  `studio/tts_cloud.py`. **Preview providers** are `flite` and `sapi`. The `test` provider is a
  production voice only when `STUDIO_TEST_MODE=1`.
- `narrate` (production) refuses a preview provider. A missing key raises
  `Refusing to fall back to a preview voice`. **There is no fallback.**
- `narrate --preview-voice` writes to `narration/preview/`.
  - `render --draft` uses that narration at full resolution with a burned-in **"DRAFT VOICE - NOT
    FOR PUBLISHING"** watermark.
  - `render --preview` does the same at low resolution.
  - QC always fails these renders on "production (natural) voice", so a preview can never be
    approved as final.
- **Timing.** Each sentence is synthesised separately, so sentence timings are exact. For
  Deepgram, the clip is then transcribed with `/v1/listen?model=nova-3`, and the STT words are
  aligned back to the script text with difflib. If fewer than 60% of words align, the word
  timings are dropped and subtitles fall back to sentence timings. `qc` reports which source was
  used.
- **Paragraph mode (natural delivery).** Set `"chunking": "paragraph"` in the script's `voice`
  block. Each paragraph (separated by a blank line in the narration) is voiced in one request,
  up to 1,800 characters, so the voice keeps its intonation across sentences instead of
  restarting at every full stop. Paragraphs are joined with a 0.5 s pause. Sentence timings
  come from the aligned word timings, with a proportional fallback. Sentence mode remains the
  default for older projects.
- **Flux voices.** A `voice.voice` of the form `flux-<name>-en` uses Deepgram Flux TTS
  (`/v2/speak`, $0.045 per 1k characters, metered as `tts_flux`). `"expressivity"` is an
  integer from -2 (calm) to 2 (animated); it is refused for Aura-2 voices.
  A scene may set its own `"expressivity"`: one integer, or a list with one value per
  paragraph, so the delivery follows the emotion of each passage (calm for reflection, more
  animated for a reveal). A changed delivery invalidates that scene's cached take.
  A scene may also set `"speed"` (0.7 to 1.3, sent to the provider; production never time-stretches),
  for example a slower, more reflective ending.
- **Caching.** Narration is cached by text, voice and provider, so re-renders cost no credit.

## Choosing the narrator

`python -m studio audition <project> --voices a,b,c --scene s1 --scene s2` reads the same passage
in several Aura-2 or Flux voices into `projects/<id>/auditions/`, metered like any narration (about $0.01
per voice). The chosen voice goes into the script's `voice.voice`; it is the channel's narrator.

## Owner setup (about 5 minutes, one time, free)

1. Create a Deepgram account at deepgram.com. **Do not add a payment method.**
2. In the console, create an API key with the *Member* role.
3. Make it available to the studio. Never paste it into a chat.
   - On the Windows laptop, in PowerShell:
     `setx DEEPGRAM_API_KEY "<key>"`, then open a new terminal.
   - For Claude Code cloud sessions: add it as a network secret for host `api.deepgram.com`
     in the environment's settings.
4. Run `python -m studio doctor`. It should report `DEEPGRAM_API_KEY set`.

Optional second provider: create a Cloudflare account (free plan, no card) and an API token with
*Workers AI: Read/Edit*. Then set `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN`, and use
`"voice": {"provider": "cloudflare", "voice": "orion"}` in the script.

## Budget and credit safeguards (M2.1)

Every metered call (Deepgram TTS and STT, Cloudflare) goes through `studio/credits.py`:

- **Before each request**, the cost is estimated and checked against caps in the local ledger
  (`usage` table): total spend may not reach the $200 credit minus a $20 reserve; $2 per project;
  $5 per day; at most 2,000 characters per request. Caps can be lowered in `budget.json`.
- **A cap breach fails the job immediately** with exit code 4 (`NoRetryError`): no retry, no
  request sent.
- **HTTP 402** (credit exhausted) or **401/403** halts the provider in `credit_halts`. Nothing
  is sent to it again until the owner clears the halt (`credits --clear-halt deepgram`).
- `narrate` prints a pre-flight estimate before it spends anything.
- `python -m studio credits` shows spend by provider, day and project. The API key has the
  Member role, which cannot read Deepgram's balance, so the local ledger is the source of truth;
  it counts list prices, so it over- rather than under-estimates.

A 60-second video is about 900 characters. With Aura-2 plus STT alignment, that costs about
$0.03 of credit; a 15-minute video costs about $0.45. The $200 credit therefore covers several
hundred long videos, and nothing is ever billed.
