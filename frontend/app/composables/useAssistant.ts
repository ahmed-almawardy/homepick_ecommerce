import type { AssistantAction, AssistantCard } from '../utils/assistantCore'
import { createSilenceDetector, fitWithin, rmsLevel, speakableText, speechLanguage } from '../utils/assistantCore'

export interface AssistantMessage {
  id: string
  role: 'user' | 'assistant'
  text: string
  image?: string
  cards?: AssistantCard[]
  action?: AssistantAction | null
  actionState?: 'pending' | 'working' | 'done' | 'cancelled'
  payment?: { url: string | null; amount: string; currency: string; text: string }
  loginRequired?: boolean
  error?: boolean
}

export type CallState = 'off' | 'listening' | 'thinking' | 'speaking'

const STORAGE_KEY = 'homepick-assistant'
let nextId = 0
const newId = () => `m${Date.now().toString(36)}${(nextId++).toString(36)}`

// Browser-only voice handles (never serialised into state).
let recorder: MediaRecorder | null = null
let stream: MediaStream | null = null
let audioContext: AudioContext | null = null
let analyser: AnalyserNode | null = null
let frame = 0

function pickAudioType(): string {
  const types = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus']
  return types.find(type => typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported?.(type)) || ''
}

export function useAssistant() {
  const api = useStoreApi()
  const { t, locale } = useLocale()
  const open = useState('assistant-open', () => false)
  const messages = useState<AssistantMessage[]>('assistant-messages', () => [])
  const conversationId = useState<string | null>('assistant-conversation', () => null)
  const busy = useState('assistant-busy', () => false)
  const recording = useState('assistant-recording', () => false)
  const transcribing = useState('assistant-transcribing', () => false)
  const callState = useState<CallState>('assistant-call', () => 'off')
  const notice = useState('assistant-notice', () => '')

  function persist() {
    try {
      const recent = messages.value.slice(-40).map(({ image, ...rest }) => ({ ...rest, image: image ? 'shared' : undefined }))
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ conversationId: conversationId.value, messages: recent }))
    } catch { /* storage unavailable */ }
  }

  function restore() {
    if (messages.value.length) return
    try {
      const saved = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || 'null')
      if (saved?.messages?.length) {
        messages.value = saved.messages
        conversationId.value = saved.conversationId
      }
    } catch { /* ignore */ }
  }

  function errorText(error: any): string {
    return error?.data?.detail && typeof error.data.detail === 'string' ? error.data.detail : t('assistant.error')
  }

  async function send(text: string, image: string | null = null, mode: 'text' | 'voice' = 'text'): Promise<string | null> {
    const message = text.trim()
    if ((!message && !image) || busy.value) return null
    messages.value.push({ id: newId(), role: 'user', text: message, image: image || undefined })
    busy.value = true
    try {
      const response = await api<{
        conversation_id: string; reply: string; cards: AssistantCard[]; action: AssistantAction | null; login_required: boolean
      }>('/assistant/chat', {
        method: 'POST', credentials: 'include',
        body: { conversation_id: conversationId.value, message, image, locale: locale.value, mode },
      })
      conversationId.value = response.conversation_id
      messages.value.push({
        id: newId(), role: 'assistant', text: response.reply, cards: response.cards, action: response.action,
        actionState: response.action ? 'pending' : undefined, loginRequired: response.login_required,
      })
      return response.reply
    } catch (error) {
      const reply = errorText(error)
      messages.value.push({ id: newId(), role: 'assistant', text: reply, error: true })
      return reply
    } finally {
      busy.value = false
      persist()
    }
  }

  async function confirm(message: AssistantMessage) {
    if (!message.action || message.actionState !== 'pending') return
    message.actionState = 'working'
    try {
      const result = await api<{ order_number: string; payment_url: string | null; pay_now?: string; total: string; currency: string; payment_error?: string }>(
        `/assistant/actions/${message.action.id}/confirm`, { method: 'POST', credentials: 'include' },
      )
      message.actionState = 'done'
      const amount = result.pay_now || result.total
      const key = message.action.kind === 'new_order' ? 'assistant.placed' : 'assistant.added'
      messages.value.push({
        id: newId(), role: 'assistant', text: result.payment_error || t(key, { order: result.order_number, amount: `${result.currency} ${amount}` }),
        payment: { url: result.payment_url, amount, currency: result.currency, text: t('assistant.goToPayment') },
      })
    } catch (error) {
      message.actionState = 'pending'
      messages.value.push({ id: newId(), role: 'assistant', text: errorText(error), error: true })
      if ((error as any)?.status === 404 || (error as any)?.statusCode === 404 || (error as any)?.status === 409) message.actionState = 'cancelled'
    } finally {
      persist()
    }
  }

  async function cancel(message: AssistantMessage) {
    if (!message.action || message.actionState !== 'pending') return
    message.actionState = 'cancelled'
    try {
      await api(`/assistant/actions/${message.action.id}/cancel`, { method: 'POST', credentials: 'include' })
    } catch { /* already expired: nothing to undo */ }
    messages.value.push({ id: newId(), role: 'assistant', text: t('assistant.cancelled') })
    persist()
  }

  /** Shrink a photo to at most 1024 px and re-encode as JPEG (keeps AI usage and upload small). */
  async function preparePhoto(file: File): Promise<string> {
    const bitmap = await createImageBitmap(file)
    const { width, height } = fitWithin(bitmap.width, bitmap.height, 1024)
    const canvas = document.createElement('canvas')
    canvas.width = width
    canvas.height = height
    canvas.getContext('2d')!.drawImage(bitmap, 0, 0, width, height)
    bitmap.close?.()
    let quality = 0.82
    let dataUrl = canvas.toDataURL('image/jpeg', quality)
    while (dataUrl.length > 2_600_000 && quality > 0.4) {
      quality -= 0.15
      dataUrl = canvas.toDataURL('image/jpeg', quality)
    }
    return dataUrl
  }

  async function transcribe(blob: Blob): Promise<string> {
    const body = new FormData()
    const extension = blob.type.includes('mp4') ? 'm4a' : blob.type.includes('ogg') ? 'ogg' : 'webm'
    body.append('audio', blob, `voice.${extension}`)
    const result = await api<{ text: string }>('/assistant/transcribe', { method: 'POST', body, credentials: 'include' })
    return result.text
  }

  async function openMicrophone(): Promise<boolean> {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      notice.value = t('assistant.micUnsupported')
      return false
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
      return true
    } catch {
      notice.value = t('assistant.micDenied')
      return false
    }
  }

  function closeMicrophone() {
    cancelAnimationFrame(frame)
    if (recorder && recorder.state !== 'inactive') recorder.stop()
    recorder = null
    stream?.getTracks().forEach(track => track.stop())
    stream = null
    audioContext?.close().catch(() => {})
    audioContext = null
    analyser = null
  }

  function record(): Promise<Blob> {
    return new Promise((resolve) => {
      const chunks: Blob[] = []
      const type = pickAudioType()
      recorder = new MediaRecorder(stream!, type ? { mimeType: type } : undefined)
      recorder.ondataavailable = event => event.data.size && chunks.push(event.data)
      recorder.onstop = () => resolve(new Blob(chunks, { type: recorder?.mimeType || type || 'audio/webm' }))
      recorder.start()
    })
  }

  // ------------------------------------------------------------------ voice note (tap to record, tap to send)
  async function toggleVoiceNote() {
    notice.value = ''
    if (recording.value) {
      recorder?.stop()
      return
    }
    if (!(await openMicrophone())) return
    recording.value = true
    const blob = await record()
    recording.value = false
    closeMicrophone()
    if (blob.size < 1500) return
    transcribing.value = true
    try {
      const text = await transcribe(blob)
      if (text) await send(text)
    } catch (error) {
      messages.value.push({ id: newId(), role: 'assistant', text: errorText(error), error: true })
    } finally {
      transcribing.value = false
    }
  }

  // ------------------------------------------------------------------ voice call (hands-free loop)
  function speak(text: string): Promise<void> {
    return new Promise((resolve) => {
      const synth = window.speechSynthesis
      const spoken = speakableText(text)
      if (!synth || !spoken) return resolve()
      const utterance = new SpeechSynthesisUtterance(spoken)
      utterance.lang = speechLanguage(spoken, locale.value)
      const voice = synth.getVoices().find(v => v.lang.toLowerCase().startsWith(utterance.lang.slice(0, 2).toLowerCase()))
      if (voice) utterance.voice = voice
      utterance.onend = () => resolve()
      utterance.onerror = () => resolve()
      synth.cancel()
      synth.speak(utterance)
    })
  }

  async function listenOnce(): Promise<Blob | null> {
    if (!stream) return null
    if (!audioContext) {
      audioContext = new AudioContext()
      analyser = audioContext.createAnalyser()
      analyser.fftSize = 1024
      audioContext.createMediaStreamSource(stream).connect(analyser)
    }
    const samples = new Uint8Array(analyser!.fftSize)
    const detector = createSilenceDetector()
    const recorded = record()
    await new Promise<void>((resolve) => {
      const tick = () => {
        if (callState.value === 'off') return resolve()
        analyser!.getByteTimeDomainData(samples)
        const state = detector.update(rmsLevel(samples), performance.now())
        if (state === 'done' || state === 'idle-timeout') return resolve()
        frame = requestAnimationFrame(tick)
      }
      frame = requestAnimationFrame(tick)
    })
    if (recorder && recorder.state !== 'inactive') recorder.stop()
    const blob = await recorded
    return detector.heardSpeech && callState.value !== 'off' ? blob : null
  }

  // A function (not an inline comparison) because "End call" can change the state during any await.
  const callEnded = () => callState.value === 'off'

  async function startCall() {
    notice.value = ''
    if (!callEnded()) return
    if (!(await openMicrophone())) return
    callState.value = 'listening'
    while (!callEnded()) {
      callState.value = 'listening'
      const blob = await listenOnce()
      if (callEnded()) break
      if (!blob || blob.size < 1500) continue
      callState.value = 'thinking'
      let reply: string | null = null
      try {
        const text = await transcribe(blob)
        if (!text) continue
        reply = await send(text, null, 'voice')
      } catch (error) {
        reply = errorText(error)
      }
      if (callEnded() || !reply) continue
      callState.value = 'speaking'
      await speak(reply)
    }
  }

  function interruptSpeech() {
    window.speechSynthesis?.cancel()
  }

  function endCall() {
    callState.value = 'off'
    window.speechSynthesis?.cancel()
    closeMicrophone()
  }

  return {
    open, messages, busy, recording, transcribing, callState, notice,
    restore, send, confirm, cancel, preparePhoto, toggleVoiceNote, startCall, endCall, interruptSpeech,
  }
}
