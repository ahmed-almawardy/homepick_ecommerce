<script setup lang="ts">
// Floating Homepick assistant: a round button at the bottom right that opens a chat panel.
// Customers can type, send a photo, record a voice note, or start a hands-free voice call.
const { t } = useLocale()
const assistant = useAssistant()
const { open, messages, busy, recording, transcribing, callState, notice } = assistant

const draft = ref('')
const photo = ref<string | null>(null)
const photoInput = ref<HTMLInputElement | null>(null)
const textInput = ref<HTMLTextAreaElement | null>(null)
const list = ref<HTMLElement | null>(null)
const launcher = ref<HTMLButtonElement | null>(null)

const suggestions = computed(() => ['find', 'offers', 'track', 'add'].map(key => t(`assistant.suggestions.${key}`)))
const lastAssistantText = computed(() => [...messages.value].reverse().find(m => m.role === 'assistant')?.text || '')
const lastUserText = computed(() => [...messages.value].reverse().find(m => m.role === 'user')?.text || '')
const callStatus = computed(() => ({
  off: '', listening: t('assistant.callListening'), thinking: t('assistant.callThinking'), speaking: t('assistant.callSpeaking'),
}[callState.value]))

onMounted(() => {
  assistant.restore()
  window.addEventListener('keydown', onWindowKeydown)
})
onBeforeUnmount(() => window.removeEventListener('keydown', onWindowKeydown))

watch(open, async (isOpen) => {
  if (isOpen) {
    await nextTick()
    textInput.value?.focus()
    scrollToEnd()
  } else {
    assistant.endCall()
  }
})
watch(() => messages.value.length, () => nextTick(scrollToEnd))

function scrollToEnd() {
  if (list.value) list.value.scrollTop = list.value.scrollHeight
}

function toggle() {
  open.value = !open.value
  if (!open.value) nextTick(() => launcher.value?.focus())
}

async function submit() {
  const text = draft.value
  const image = photo.value
  if (!text.trim() && !image) return
  draft.value = ''
  photo.value = null
  await assistant.send(text, image)
  nextTick(() => textInput.value?.focus())
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault()
    submit()
  }
}

async function onPhotoPicked(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0]
  ;(event.target as HTMLInputElement).value = ''
  if (!file) return
  notice.value = ''
  try {
    photo.value = await assistant.preparePhoto(file)
  } catch {
    notice.value = t('assistant.photoTooBig')
  }
}

// Escape ends a call first, then closes the panel (listens on the window, so it works wherever focus is).
function onWindowKeydown(event: KeyboardEvent) {
  if (event.key !== 'Escape' || !open.value) return
  if (callState.value !== 'off') endCall()
  else toggle()
}

function endCall() {
  assistant.endCall()
  nextTick(() => textInput.value?.focus())
}
</script>

<template>
  <div class="hp-assistant">
    <Transition name="hp-panel">
      <section
        v-if="open"
        id="hp-assistant-panel"
        class="hp-panel"
        role="dialog"
        :aria-label="t('assistant.title')"
      >
        <header class="hp-panel-head">
          <span class="hp-panel-mark" aria-hidden="true">
            <svg viewBox="0 0 64 64"><use href="#hp-h-mark" /></svg>
          </span>
          <div class="hp-panel-title">
            <h2>{{ t('assistant.title') }}</h2>
            <p>{{ t('assistant.subtitle') }}</p>
          </div>
          <button type="button" class="hp-icon-btn" :aria-label="t('assistant.call')" :title="t('assistant.call')" @click="assistant.startCall()">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2" /></svg>
          </button>
          <button type="button" class="hp-icon-btn" :aria-label="t('assistant.close')" :title="t('assistant.close')" @click="toggle">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" /></svg>
          </button>
        </header>

        <div ref="list" class="hp-messages" role="log" aria-live="polite">
          <div v-if="!messages.length" class="hp-msg hp-msg--assistant">
            <p class="hp-msg-text" dir="auto">{{ t('assistant.welcome') }}</p>
            <div class="hp-suggestions">
              <button v-for="suggestion in suggestions" :key="suggestion" type="button" class="hp-chip" @click="assistant.send(suggestion)">{{ suggestion }}</button>
            </div>
          </div>
          <AssistantMessage
            v-for="message in messages"
            :key="message.id"
            :message="message"
            @confirm="assistant.confirm(message)"
            @cancel="assistant.cancel(message)"
            @ask="text => assistant.send(text)"
          />
          <div v-if="busy || transcribing" class="hp-msg hp-msg--assistant hp-msg--status">
            <HomepickLoader size="inline" :label="transcribing ? t('assistant.transcribing') : t('assistant.thinking')" />
          </div>
        </div>

        <p v-if="notice" class="hp-notice" role="alert">{{ notice }}</p>

        <form class="hp-composer" @submit.prevent="submit">
          <div v-if="photo" class="hp-photo-preview">
            <img :src="photo" :alt="t('assistant.photoSent')">
            <button type="button" class="hp-icon-btn hp-icon-btn--small" :aria-label="t('assistant.removePhoto')" @click="photo = null">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" /></svg>
            </button>
          </div>
          <div class="hp-composer-row">
            <button type="button" class="hp-icon-btn" :aria-label="t('assistant.attachPhoto')" :title="t('assistant.attachPhoto')" :disabled="busy" @click="photoInput?.click()">
              <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="3" /><circle cx="12" cy="12" r="3.5" /><path d="M8 5l1.5-2h5L16 5" /></svg>
            </button>
            <input ref="photoInput" type="file" accept="image/jpeg,image/png,image/webp,image/heic,image/*" hidden @change="onPhotoPicked">
            <label class="hp-visually-hidden" for="hp-assistant-input">{{ t('assistant.placeholder') }}</label>
            <textarea
              id="hp-assistant-input"
              ref="textInput"
              v-model="draft"
              rows="1"
              maxlength="2000"
              :placeholder="recording ? t('assistant.recording') : t('assistant.placeholder')"
              :disabled="recording"
              @keydown="onKeydown"
            />
            <button
              v-if="!draft.trim() && !photo"
              type="button"
              class="hp-icon-btn"
              :class="{ 'is-recording': recording }"
              :aria-label="recording ? t('assistant.stopRecording') : t('assistant.recordVoice')"
              :title="recording ? t('assistant.stopRecording') : t('assistant.recordVoice')"
              :aria-pressed="recording"
              :disabled="busy || transcribing"
              @click="assistant.toggleVoiceNote()"
            >
              <svg v-if="!recording" viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></svg>
              <svg v-else viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="2" /></svg>
            </button>
            <button v-else type="submit" class="hp-icon-btn hp-icon-btn--send" :aria-label="t('assistant.send')" :disabled="busy">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h15M13 6l6 6-6 6" /></svg>
            </button>
          </div>
        </form>

        <Transition name="hp-overlay">
          <div v-if="callState !== 'off'" class="hp-call" role="group" :aria-label="t('assistant.callTitle')">
            <button
              type="button"
              class="hp-call-ring"
              :class="`is-${callState}`"
              :aria-label="callStatus"
              :disabled="callState !== 'speaking'"
              @click="assistant.interruptSpeech()"
            >
              <svg viewBox="0 0 64 64" aria-hidden="true">
                <circle class="hp-call-track" cx="32" cy="32" r="29" />
                <g class="hp-call-orbit"><circle class="hp-call-arc" cx="32" cy="32" r="29" /><circle class="hp-call-pick" cx="61" cy="32" r="3.6" /></g>
                <use href="#hp-h-mark" />
              </svg>
            </button>
            <p class="hp-call-status" aria-live="assertive">{{ callStatus }}</p>
            <p v-if="callState === 'speaking' && lastAssistantText" class="hp-call-caption" dir="auto">{{ lastAssistantText }}</p>
            <p v-else-if="callState === 'thinking' && lastUserText" class="hp-call-caption hp-call-caption--user" dir="auto">“{{ lastUserText }}”</p>
            <button type="button" class="hp-btn hp-call-end" @click="endCall">{{ t('assistant.endCall') }}</button>
          </div>
        </Transition>
      </section>
    </Transition>

    <button
      ref="launcher"
      type="button"
      class="hp-launcher"
      :class="{ 'is-open': open }"
      :aria-expanded="open"
      aria-controls="hp-assistant-panel"
      :aria-label="open ? t('assistant.close') : t('assistant.open')"
      @click="toggle"
    >
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <defs>
          <path id="hp-h-mark" d="M24.19 20L24.07 20.02L23.82 20.07L23.7 20.1L23.47 20.2L23.36 20.26L23.15 20.4L22.96 20.56L22.8 20.75L22.72 20.85L22.66 20.96L22.55 21.19L22.47 21.42L22.44 21.55L22.4 21.79L22.4 44L27.8 44L27.8 34.52L36.2 37.88L36.2 44L41.6 44L41.6 26.51L36.2 24.2L36.2 32.48L27.8 29.12L27.8 21.92L27.8 21.79L27.76 21.55L27.7 21.3L27.65 21.19L27.6 21.07L27.48 20.85L27.32 20.65L27.15 20.48L26.95 20.32L26.84 20.26L26.73 20.2L26.5 20.1L26.25 20.04L26.01 20Z" />
        </defs>
        <g v-if="!open" class="hp-launcher-mark">
          <use href="#hp-h-mark" transform="translate(-9.6 -9.6) scale(1.3)" />
          <circle class="hp-launcher-pick" cx="32" cy="21.1" r="3.1" />
        </g>
        <path v-else class="hp-launcher-close" d="M23 23l18 18M41 23 23 41" />
      </svg>
      <span class="hp-launcher-label" aria-hidden="true">{{ t('assistant.open') }}</span>
    </button>
  </div>
</template>
