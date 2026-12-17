# AI shopping assistant

A round Homepick button at the bottom right of the storefront opens a chat with an AI assistant. Customers can **type**, **send a photo**, **record a voice note** or **start a voice call**. It runs on **Cloudflare Workers AI**, within its free daily allowance.

The assistant only does these things:

| It can | How |
|---|---|
| Find products and current offers | Searches the real catalog and offers; shows product and offer cards |
| Describe a product | Description, price, stock, rating and variants from the database |
| Show and track the customer's orders | Only the signed-in customer's own orders |
| Place a new order | Shows a summary card; **nothing happens until the customer taps Confirm** |
| Add products to an order that hasn't shipped | Summary card, then Confirm. For an already-paid order the customer pays **only the difference** |

Anything else (general questions, other shops, cancelling or refunding, changing prices) gets a one-line reply saying it can only help with Homepick products and orders. The model has no other tools, so it cannot do anything else, even if a customer asks it to.

## Turning it on

1. **Create a Cloudflare token.** In the Cloudflare dashboard, go to *My Profile → API Tokens → Create Token* and use the "Workers AI" template (permission *Account → Workers AI → Read*). Copy your **Account ID** from the dashboard home page.
2. **Add both to the server's env file** (`.env` for production, `.env.staging` for staging), then recreate the API container (`make prod` or `make staging`):
   ```ini
   CLOUDFLARE_ACCOUNT_ID=your-account-id
   CLOUDFLARE_API_TOKEN=your-token
   ```
3. **Switch it on** in *Admin → Features* (the `ai_assistant` row in the `main_features` table). It starts hidden. The page also shows today's AI usage.

The button appears only when **both** are true: the feature is switched on, and the Cloudflare account ID and token are set. Switching it off hides the button on the next page load, and the assistant API then answers 404.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN` | empty | Required |
| `ASSISTANT_CHAT_MODEL` | `@cf/google/gemma-4-26b-a4b-it` | Chat and photo model. It must support function calling and vision. |
| `ASSISTANT_STT_MODEL` | `@cf/openai/whisper-large-v3-turbo` | Speech-to-text for voice notes and calls (detects Arabic and English automatically) |
| `ASSISTANT_DAILY_NEURON_BUDGET` | `9000` | The assistant stops for the day at this usage |
| `ASSISTANT_MESSAGES_PER_10_MINUTES` | `30` | Per signed-in customer, or per visitor IP address |
| `CLOUDFLARE_API_BASE` | Cloudflare's API | Change only to route through Cloudflare AI Gateway |

If you change the chat model, also set `ASSISTANT_NEURONS_PER_M_INPUT` and `ASSISTANT_NEURONS_PER_M_OUTPUT` from [Cloudflare's pricing page](https://developers.cloudflare.com/workers-ai/platform/pricing/), so the daily budget stays accurate.

## Staying free

Workers AI includes **10,000 neurons per day** at no cost, resetting at 00:00 UTC. With the default model:

- a typical chat turn costs about **70 neurons**, so roughly 130–140 conversations a day;
- a 10-second voice note costs about **8 neurons**;
- photos are shrunk to 1024 px in the browser before upload, which keeps their cost low.

The backend counts usage in Redis and **stops at 9,000 neurons**. After that, customers see a friendly message saying the assistant is back tomorrow, and the shop works as usual. On the free Workers plan Cloudflare itself also refuses requests above 10,000, so you are never charged. If you upgrade to Workers Paid and want more usage, raise `ASSISTANT_DAILY_NEURON_BUDGET`.

**Voice replies are spoken by the customer's browser** (its built-in speech), not by Cloudflare. That's free, works offline, and speaks Arabic and English. Cloudflare's own voice models are either retired (MeloTTS) or too costly for the free allowance (Aura).

## Orders: how confirming and paying works

- **Nothing changes until Confirm.** The assistant's ordering tools only *prepare* a summary (lines, totals, amount to pay, delivery address). The customer must tap **Confirm and pay**. The server then checks prices and stock again: if a price changed since the summary, it refuses and asks the customer to review again. Each summary works once, expires after 15 minutes, and only for the customer it was made for.
- **Payment always happens on Kashier's page.** The assistant never asks for card details.
- **New order:** the same code path as checkout (`app/services/orders.py`). Prices come from the database, and the order is created as awaiting payment.
- **Adding products to an order:**

  | Order status | What happens |
  |---|---|
  | `pending_payment`, `payment_setup_failed` (not paid yet) | Products are added and the total is recalculated (including free shipping from 2,000 EGP). A new payment link opens for the new total. |
  | `processing`, `confirmed`, `packed` (paid, not shipped) | The customer pays **only for the added products** (shipping isn't charged again) through a separate Kashier payment `NH-XXXX-A1`. The products are added to the order, and stock reduced, only once Kashier confirms that payment. |
  | `shipped`, `delivered`, `completed`, `payment_failed`, `manual_review` | Not allowed; the assistant offers a new order instead |

  These changes are recorded in the `order_adjustments` table. The customer's order page and the payment-return page show the added products' payment status.
- **Old payment links:** if a customer adds products to an unpaid order and then pays an *older* link for the previous amount, the payment is recorded and the order goes to `manual_review`, so staff can contact them. It is never silently lost.

## Privacy

- **Photos** go to Cloudflare for that one answer and are **not stored**. Conversation memory replaces them with "[The customer shared a photo]".
- **Voice** recordings go to Cloudflare's speech-to-text and are not stored. Only the transcript is kept, as a chat message.
- **Conversations** are kept in Redis for 2 hours (the latest 24 messages), linked to the customer's account or, for visitors, their IP address. The browser keeps a copy for the current tab.
- **Orders:** customers can only see and change their own. The assistant uses the customer's normal sign-in session, and signing in is required for anything about orders.

Workers AI models are hosted by Cloudflare. Check Cloudflare's data-processing terms against your privacy policy, and mention the assistant there.

## Where the code is

| Part | Files |
|---|---|
| Feature switch | `backend/app/services/features.py`, `api/v1/features.py`, admin endpoints in `api/v1/admin.py`, `frontend/app/pages/admin/features.vue` |
| Assistant API | `backend/app/api/v1/assistant.py` (`/assistant/chat`, `/transcribe`, `/actions/{id}/confirm`, `/cancel`) |
| Model, rules, memory | `backend/app/services/assistant/agent.py` (system prompt), `cloudflare.py`, `budget.py` |
| Tools (all it can do) | `backend/app/services/assistant/tools.py` |
| Order changes and payments | `backend/app/services/orders.py`, `api/v1/webhooks.py`, migration `0006_assistant_and_features` |
| Widget | `frontend/app/components/AssistantWidget.vue`, `AssistantMessage.vue`, `composables/useAssistant.ts`, `utils/assistantCore.ts`, `assets/css/assistant.css` |
| Tests | `backend/tests/integration/test_assistant.py` (real PostgreSQL), `backend/tests/unit/test_assistant_unit.py`, `frontend/tests/unit/assistantCore.test.ts` |

## Limits to know

- The **admin Orders page** shows added products once they're paid (as normal order lines). A pending "pay the difference" isn't listed there yet; it's in the `order_adjustments` table and on the customer's order page.
- Answer quality depends on the model. The rules and tools stop it from doing anything outside the list above, but its wording can still be imperfect. Try it on staging first.
- **Voice calls** need a browser with microphone access and speech synthesis (current Chrome, Edge, Safari and Firefox). Where speech isn't available, customers can still type or send voice notes.
- The mobile apps don't have the assistant yet; it's on the web storefront only.
