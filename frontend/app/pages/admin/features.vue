<script setup lang="ts">
type Feature = { feature_name: string; description: string; show: boolean; updated_at: string | null }
type AssistantStatus = { feature_name: string; configured: boolean; chat_model: string; neurons_used_today: number; daily_budget: number }

const api = useAdminApi()
const items = ref<Feature[]>([])
const assistant = ref<AssistantStatus | null>(null)
const loading = ref(true)
const saving = ref('')
const error = ref('')
const notice = ref('')

const labels: Record<string, string> = { ai_assistant: 'AI shopping assistant' }
const usagePercent = computed(() => assistant.value
  ? Math.min(100, Math.round((assistant.value.neurons_used_today / assistant.value.daily_budget) * 100))
  : 0)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const result = await api.get<{ items: Feature[]; assistant: AssistantStatus }>('features')
    items.value = result.items
    assistant.value = result.assistant
  } catch (e: any) {
    error.value = e?.data?.detail || 'Could not load features.'
  } finally {
    loading.value = false
  }
}

async function toggle(feature: Feature) {
  const next = !feature.show
  saving.value = feature.feature_name
  error.value = ''
  notice.value = ''
  try {
    await api.patch(`features/${feature.feature_name}`, { show: next })
    feature.show = next
    notice.value = `${labels[feature.feature_name] || feature.feature_name} is now ${next ? 'shown' : 'hidden'} on the storefront.`
  } catch (e: any) {
    error.value = e?.data?.detail || 'Could not save the change.'
  } finally {
    saving.value = ''
  }
}

onMounted(load)
</script>

<template>
  <AdminShell active="features">
    <div class="admin-page-heading">
      <div>
        <span class="admin-eyebrow">STOREFRONT</span>
        <h1>Features</h1>
        <p>Show or hide optional features on the storefront. Changes apply to new page loads.</p>
      </div>
    </div>
    <p v-if="error" class="admin-alert error">{{ error }}</p>
    <p v-if="notice" class="admin-alert success" role="status">{{ notice }}</p>

    <section class="admin-panel">
      <HomepickLoader v-if="loading" label="Loading features…" />
      <div v-else class="admin-feature-list">
        <article v-for="feature in items" :key="feature.feature_name" class="admin-feature-row">
          <div class="admin-feature-text">
            <h2>{{ labels[feature.feature_name] || feature.feature_name }}</h2>
            <p>{{ feature.description }}</p>
            <code>{{ feature.feature_name }}</code>
          </div>
          <button
            type="button"
            class="admin-switch"
            role="switch"
            :aria-checked="feature.show"
            :aria-label="`Show ${labels[feature.feature_name] || feature.feature_name}`"
            :disabled="saving === feature.feature_name"
            @click="toggle(feature)"
          >
            <span class="admin-switch-track"><span class="admin-switch-thumb" /></span>
            <span class="admin-switch-label">{{ feature.show ? 'Shown' : 'Hidden' }}</span>
          </button>

          <div v-if="feature.feature_name === 'ai_assistant' && assistant" class="admin-feature-status">
            <p v-if="!assistant.configured" class="admin-alert warning">
              Cloudflare isn't set up, so the assistant stays hidden even when switched on.
              Set <code>CLOUDFLARE_ACCOUNT_ID</code> and <code>CLOUDFLARE_API_TOKEN</code> in the server's env file and restart the API.
            </p>
            <template v-else>
              <div class="admin-usage">
                <div class="admin-usage-head">
                  <span>Today's free AI usage</span>
                  <b>{{ assistant.neurons_used_today.toLocaleString() }} / {{ assistant.daily_budget.toLocaleString() }} neurons</b>
                </div>
                <div class="admin-usage-bar" role="progressbar" :aria-valuenow="usagePercent" aria-valuemin="0" aria-valuemax="100">
                  <span :style="{ width: `${usagePercent}%` }" />
                </div>
                <small>Resets at midnight UTC. When it's used up, the assistant tells customers it will be back tomorrow. Model: {{ assistant.chat_model }}</small>
              </div>
            </template>
          </div>
        </article>
      </div>
    </section>
  </AdminShell>
</template>
