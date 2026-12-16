<script setup lang="ts">
type MediaItem = { type: 'image' | 'video'; url: string; alt?: string; sort_order?: number }
type AdminVariant = {
  id?: string; sku: string; title: string; color_name: string; color_hex: string
  price: string | number; compare_at_price: string | number | null; stock_qty: number
  description: string; attributes: Record<string, string>; media: MediaItem[]; image_url: string
  position: number; is_default: boolean; is_active: boolean
}
type VariantDraft = AdminVariant & { attributesText: string; videoUrl: string }
type AdminProduct = {
  id:string; sku:string; slug:string; name:string; brand:string|null; category:string; description:string
  price:string; compare_at_price:string|null; stock_qty:number; image_url:string; images:MediaItem[]
  variants:AdminVariant[]; badge:string|null; featured:boolean; is_active:boolean
}
const api = useAdminApi()
const loading = ref(true)
const saving = ref(false)
const uploadingImage = ref(false)
const error = ref('')
const search = ref(String(useRoute().query.q || ""))
const products = ref<AdminProduct[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = 25
const pageCount = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))
const editingId = ref<string|null>(null)
const variants = ref<VariantDraft[]>([])
const originalVariantIds = ref<string[]>([])
const form = reactive({ sku:'', slug:'', name:'', brand:'NOVA HOME', category:'Small Home Appliances', description:'', price:'', compare_at_price:'', stock_qty:0, image_url:'', images:[] as MediaItem[], badge:'', featured:false, is_active:true })

async function load() {
  loading.value = true
  error.value = ''
  try {
    const result = await api.get<{items:AdminProduct[];total:number}>('products', { q: search.value || undefined, page:page.value, page_size:pageSize })
    products.value = result.items
    total.value = result.total
  } catch (e:any) { error.value = e?.data?.detail || 'Could not load products.' }
  finally { loading.value = false }
}

async function uploadProductImages(event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files || [])
  if (!files.length) return
  error.value = ''
  uploadingImage.value = true
  try {
    for (const file of files) {
      if (file.size > 10 * 1024 * 1024) throw new Error(`${file.name}: image must be 10 MB or smaller.`)
      const result = await api.upload(file)
      form.images.push({ type:'image', url:result.url, alt:form.name, sort_order:form.images.length })
      if (!form.image_url || form.image_url.startsWith('/images/products/')) form.image_url = result.url
    }
  } catch (exception:any) { error.value = exception?.data?.detail || exception?.message || 'Product photos could not be uploaded.' }
  finally { uploadingImage.value = false; input.value = '' }
}

async function uploadVariantImages(variant: VariantDraft, event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files || [])
  if (!files.length) return
  error.value = ''
  try {
    for (const file of files) {
      if (file.size > 10 * 1024 * 1024) throw new Error(`${file.name}: image must be 10 MB or smaller.`)
      const result = await api.upload(file)
      variant.media.push({ type:'image', url:result.url, alt:`${form.name} ${variant.title}`, sort_order:variant.media.length })
      if (!variant.image_url) variant.image_url = result.url
    }
  } catch (exception:any) { error.value = exception?.data?.detail || exception?.message || 'Variant photos could not be uploaded.' }
  finally { input.value = '' }
}

async function uploadVariantVideos(variant: VariantDraft, event: Event) {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files || [])
  if (!files.length) return
  error.value = ''
  try {
    for (const file of files) {
      if (file.size > 50 * 1024 * 1024) throw new Error(`${file.name}: video must be 50 MB or smaller.`)
      const result = await api.uploadVideo(file)
      variant.media.push({ type:'video', url:result.url, alt:`${form.name} ${variant.title} video`, sort_order:variant.media.length })
    }
  } catch (exception:any) { error.value = exception?.data?.detail || exception?.message || 'Variant video could not be uploaded.' }
  finally { input.value = '' }
}
function addVariantVideo(variant: VariantDraft) {
  const url = variant.videoUrl.trim()
  if (!url) return
  if (!(url.startsWith('https://') || url.startsWith('http://') || url.startsWith('/'))) {
    error.value = 'Use a valid HTTP(S) or same-origin video URL.'
    return
  }
  variant.media.push({ type:'video', url, alt:`${form.name} ${variant.title} video`, sort_order:variant.media.length })
  variant.videoUrl = ''
  error.value = ''
}
function removeMedia(mediaList: MediaItem[], index: number) { mediaList.splice(index, 1) }
function newVariant(position: number): VariantDraft {
  return { sku:`${form.sku || 'NH-PRODUCT'}-V${position + 1}`, title:'', color_name:'', color_hex:'#d4d8dc', price:form.price || '', compare_at_price:'', stock_qty:0, description:'', attributes:{}, attributesText:'', media:[], image_url:'', position, is_default:position === 0, is_active:true, videoUrl:'' }
}
function addVariant() { variants.value.push(newVariant(variants.value.length)) }
function removeVariant(index: number) { variants.value.splice(index, 1); variants.value.forEach((variant, i) => { variant.position = i }) }
function searchProducts() { page.value = 1; load() }
function changePage(delta: number) { page.value = Math.min(pageCount.value, Math.max(1, page.value + delta)); load() }
function resetForm() {
  editingId.value = null
  variants.value = []
  originalVariantIds.value = []
  Object.assign(form, { sku:'', slug:'', name:'', brand:'NOVA HOME', category:'Small Home Appliances', description:'', price:'', compare_at_price:'', stock_qty:0, image_url:'', images:[], badge:'', featured:false, is_active:true })
}
function editProduct(product: AdminProduct) {
  editingId.value = product.id
  Object.assign(form, { ...product, brand:product.brand || '', images:product.images?.length ? [...product.images] : (product.image_url ? [{ type:'image', url:product.image_url, alt:product.name, sort_order:0 }] : []), compare_at_price: product.compare_at_price || '', badge: product.badge || '' })
  variants.value = (product.variants || []).map(variant => ({
    ...variant,
    attributesText:Object.entries(variant.attributes || {}).map(([key, value]) => `${key}=${value}`).join('\n'),
    videoUrl:'',
    media:[...(variant.media || [])],
    color_name:variant.color_name || '', color_hex:variant.color_hex || '#d4d8dc',
    compare_at_price:variant.compare_at_price || '',
  }))
  originalVariantIds.value = (product.variants || []).map(variant => variant.id).filter(Boolean) as string[]
  window.scrollTo({ top:0, behavior:'smooth' })
}
function attributesFromText(value: string): Record<string, string> {
  return Object.fromEntries(value.split('\n').map(line => line.trim()).filter(Boolean).map(line => {
    const separator = line.indexOf('=')
    return separator < 1 ? [line, ''] : [line.slice(0, separator).trim(), line.slice(separator + 1).trim()]
  }).filter(([key]) => key))
}
async function persistVariants(productId: string) {
  const keptIds = new Set(variants.value.map(variant => variant.id).filter(Boolean))
  for (const oldId of [...originalVariantIds.value]) {
    if (!keptIds.has(oldId)) {
      await api.remove(`products/${productId}/variants/${oldId}`)
      originalVariantIds.value = originalVariantIds.value.filter(id => id !== oldId)
    }
  }
  const chosenDefault = Math.max(0, variants.value.findIndex(variant => variant.is_default))
  for (let index = 0; index < variants.value.length; index++) {
    const variant = variants.value[index]!
    const payload = {
      sku:variant.sku, title:variant.title, color_name:variant.color_name || null,
      color_hex:variant.color_hex || null, price:Number(variant.price),
      compare_at_price:variant.compare_at_price ? Number(variant.compare_at_price) : null,
      stock_qty:Number(variant.stock_qty), description:variant.description,
      attributes:attributesFromText(variant.attributesText), media:variant.media,
      image_url:variant.media.find(media => media.type === 'image')?.url || '',
      position:index, is_default:index === chosenDefault, is_active:variant.is_active,
    }
    if (!payload.title.trim()) throw new Error(`Variant ${index + 1} needs an option name.`)
    if (variant.id) await api.patch(`products/${productId}/variants/${variant.id}`, payload)
    else {
      const created = await api.post<{id:string}>(`products/${productId}/variants`, payload)
      variant.id = created.id
      originalVariantIds.value.push(created.id)
    }
  }
}
async function save() {
  error.value = ''
  saving.value = true
  try {
    const images = form.images.length ? form.images : [{ type:'image' as const, url:form.image_url, alt:form.name, sort_order:0 }]
    const payload = { ...form, brand:form.brand || null, price:Number(form.price), compare_at_price:form.compare_at_price ? Number(form.compare_at_price) : null, stock_qty:Number(form.stock_qty), badge:form.badge || null, images }
    let productId = editingId.value
    if (productId) await api.patch(`products/${productId}`, payload)
    else {
      const created = await api.post<AdminProduct>('products', payload)
      productId = created.id
      editingId.value = created.id
    }
    if (productId) await persistVariants(productId)
    resetForm()
    await load()
  } catch (e:any) { error.value = e?.data?.detail || e?.message || 'The product could not be saved.' }
  finally { saving.value = false }
}
async function archive(product: AdminProduct) {
  if (!window.confirm(`Archive ${product.name}? It will be hidden from the storefront but retained in orders.`)) return
  try { await api.remove(`products/${product.id}`); await load() }
  catch (e:any) { error.value = e?.data?.detail || 'Could not archive product.' }
}
onMounted(load)
</script>

<template>
  <AdminShell active="products">
    <div class="admin-page-heading"><div><span class="admin-eyebrow">CATALOG MANAGEMENT</span><h1>Products</h1><p>Manage product information, multiple photos, videos, options, stock and pricing.</p></div><div class="admin-heading-count"><b>{{ total }}</b><small>catalog items</small></div></div>
    <p v-if="error" class="admin-alert error">{{ error }}</p>
    <section class="admin-panel admin-form-panel">
      <div class="admin-panel-heading"><div><h2>{{ editingId ? 'Edit product' : 'Add a product' }}</h2><p>Create one catalog item with multiple selectable variants and variant-specific media.</p></div><button v-if="editingId" class="admin-secondary-button" @click="resetForm">Cancel edit</button></div>
      <form class="admin-form-grid" @submit.prevent="save">
        <label>Product name<input v-model="form.name" required minlength="2" maxlength="220" placeholder="e.g. Stainless Gas Cooker 5 Burners"></label>
        <label>Brand<input v-model="form.brand" maxlength="120" placeholder="Manufacturer / brand"></label>
        <label>Base SKU<input v-model="form.sku" required placeholder="NH-CK-5B"></label>
        <label>URL slug<input v-model="form.slug" required pattern="[a-z0-9]+(-[a-z0-9]+)*" placeholder="nova-gas-cooker-5-burners"></label>
        <label>Category<select v-model="form.category"><option>Cookers</option><option>Cooling Appliances</option><option>Small Home Appliances</option><option>Washing Machines</option><option>Televisions</option><option>Air Conditioners</option><option>Water Heaters</option></select></label>
        <label>Base price (EGP)<input v-model="form.price" type="number" min="0.01" step="0.01" required></label>
        <label>Compare-at price (EGP)<input v-model="form.compare_at_price" type="number" min="0.01" step="0.01"></label>
        <label>Base stock quantity<input v-model.number="form.stock_qty" type="number" min="0" step="1" required></label>
        <label>Badge<input v-model="form.badge" maxlength="50" placeholder="Best seller / New / Offer"></label>
        <label class="span-2">Primary image URL<input v-model="form.image_url" required placeholder="/media/your-product-photo.webp"></label>
        <label class="span-2">Upload multiple product photos<input type="file" multiple accept="image/jpeg,image/png,image/webp" :disabled="uploadingImage" @change="uploadProductImages"><small>{{ uploadingImage ? 'Uploading photos…' : 'Select multiple JPEG, PNG or WebP photos · up to 10 MB each' }}</small></label>
        <div v-if="form.images.length" class="admin-media-preview span-2"><div v-for="(media,index) in form.images" :key="media.url" class="admin-media-thumb"><img :src="media.url" :alt="media.alt || 'Product photo'"><button type="button" @click="removeMedia(form.images,index)" aria-label="Remove photo">×</button><small>Photo {{ index + 1 }}</small></div></div>
        <label class="span-2">Product description<textarea v-model="form.description" rows="3" maxlength="10000" /></label>
        <div class="admin-form-options"><label class="admin-check"><input v-model="form.featured" type="checkbox"> Featured product</label><label class="admin-check"><input v-model="form.is_active" type="checkbox"> Visible on storefront</label></div>

        <section class="admin-variant-builder span-2">
          <div class="admin-variant-builder-heading"><div><h3>Product variants</h3><p>Each option can have its own SKU, color, price, stock, description, specifications, photos and video links.</p></div><button type="button" class="admin-secondary-button" @click="addVariant">＋ Add variant</button></div>
          <p v-if="!variants.length" class="admin-variant-empty">No variants added. Add options such as Stainless Steel / Black, 8 KG / 10 KG, or different sizes.</p>
          <article v-for="(variant,index) in variants" :key="variant.id || `new-${index}`" class="admin-variant-card">
            <div class="admin-variant-card-heading"><b>Variant {{ index + 1 }} <small v-if="variant.is_default">· Default option</small></b><button type="button" class="admin-remove-variant" @click="removeVariant(index)">Remove</button></div>
            <div class="admin-variant-fields">
              <label>Option name<input v-model="variant.title" required placeholder="Stainless Steel / 5 Burners"></label>
              <label>Variant SKU<input v-model="variant.sku" required></label>
              <label>Color name<input v-model="variant.color_name" placeholder="Stainless Steel"></label>
              <label>Color code<input v-model="variant.color_hex" type="color"></label>
              <label>Price (EGP)<input v-model="variant.price" type="number" min="0.01" step="0.01" required></label>
              <label>Compare-at price<input v-model="variant.compare_at_price" type="number" min="0.01" step="0.01"></label>
              <label>Available quantity<input v-model.number="variant.stock_qty" type="number" min="0" step="1" required></label>
              <label class="admin-check"><input v-model="variant.is_default" type="checkbox"> Default selected option</label>
              <label class="span-2">Variant-specific description<textarea v-model="variant.description" rows="2" placeholder="Description shown when this option is selected"></textarea></label>
              <label class="span-2">Specifications (one per line, format: Name=Value)<textarea v-model="variant.attributesText" rows="3" placeholder="Capacity=5 burners&#10;Material=Stainless steel&#10;Width=90 cm"></textarea></label>
              <label class="span-2">Upload multiple photos for this variant<input type="file" multiple accept="image/jpeg,image/png,image/webp" @change="uploadVariantImages(variant,$event)"><small>All photos appear in the customer's gallery when this variant is selected.</small></label>
              <label class="span-2">Upload product videos<input type="file" multiple accept="video/mp4,video/webm" @change="uploadVariantVideos(variant,$event)"><small>MP4 or WebM · maximum 50 MB per video</small></label>
              <label class="span-2">Or add a hosted video URL<input v-model="variant.videoUrl" type="url" placeholder="https://your-cdn.com/product-demo.mp4"></label>
              <div class="admin-variant-video-action span-2"><button type="button" class="admin-secondary-button" @click="addVariantVideo(variant)">＋ Add video URL</button></div>
              <div v-if="variant.media.length" class="admin-media-preview span-2"><div v-for="(media,mediaIndex) in variant.media" :key="media.url" class="admin-media-thumb"><img v-if="media.type==='image'" :src="media.url" alt="Variant media"><div v-else class="admin-video-preview">▶<small>VIDEO</small></div><button type="button" @click="removeMedia(variant.media,mediaIndex)" aria-label="Remove media">×</button><small>{{ media.type === 'video' ? 'Video' : 'Photo' }} {{ mediaIndex + 1 }}</small></div></div>
            </div>
          </article>
        </section>
        <div class="admin-form-submit"><button class="admin-primary-button" type="submit" :disabled="saving || uploadingImage">{{ saving ? 'Saving product and variants…' : editingId ? 'Save product and variants' : 'Create product and variants' }}</button></div>
      </form>
    </section>
    <section class="admin-panel admin-list-panel">
      <div class="admin-panel-heading"><div><h2>Product catalog</h2><p>{{ total }} products registered</p></div><div class="admin-search-control"><input v-model="search" type="search" placeholder="Search name, SKU or category" @keyup.enter="searchProducts"><button @click="searchProducts">Search</button></div></div>
      <div class="admin-table-scroll"><table class="admin-table"><thead><tr><th>Product</th><th>SKU / Category</th><th>Price</th><th>Stock</th><th>Options</th><th>Status</th><th>Actions</th></tr></thead><tbody><tr v-for="product in products" :key="product.id"><td><div class="admin-product-cell"><img :src="product.image_url" :alt="product.name"><b>{{ product.name }}</b></div></td><td><b>{{ product.sku }}</b><small>{{ product.category }}</small></td><td><b>{{ Number(product.price).toLocaleString('en-EG') }} EGP</b><small v-if="product.compare_at_price">Was {{ Number(product.compare_at_price).toLocaleString('en-EG') }}</small></td><td><span :class="product.stock_qty <= 5 ? 'admin-stock-low' : ''">{{ product.stock_qty }}</span></td><td>{{ product.variants?.filter(variant => variant.is_active).length || 0 }}</td><td><span class="admin-status" :class="product.is_active ? 'status-paid' : 'status-failed'">{{ product.is_active ? 'Active' : 'Archived' }}</span></td><td><div class="admin-row-actions"><button @click="editProduct(product)">Edit</button><button v-if="product.is_active" class="danger" @click="archive(product)">Archive</button></div></td></tr><tr v-if="!loading && !products.length"><td colspan="7" class="admin-table-empty">No products found.</td></tr></tbody></table><div v-if="loading" class="admin-loading-inline">Loading products…</div><div class="admin-pagination"><small>Showing {{ total ? (page-1)*pageSize+1 : 0 }}–{{ Math.min(page*pageSize,total) }} of {{ total }} products</small><div><button :disabled="page<=1 || loading" @click="changePage(-1)">Previous</button><span>Page {{ page }} / {{ pageCount }}</span><button :disabled="page>=pageCount || loading" @click="changePage(1)">Next</button></div></div></div>
    </section>
  </AdminShell>
</template>

<style scoped>
.admin-variant-builder{margin-top:12px;border-top:1px solid var(--line);padding-top:20px}.admin-variant-builder-heading{display:flex;align-items:flex-start;justify-content:space-between;gap:15px;margin-bottom:15px}.admin-variant-builder-heading h3{font-family:Manrope,sans-serif;font-size:17px;margin:0;color:var(--ink)}.admin-variant-builder-heading p,.admin-variant-empty{font-size:11px;line-height:1.7;color:#828c95;margin:5px 0}.admin-variant-empty{padding:15px;border:1px dashed #d9dfe4;border-radius:7px}.admin-variant-card{border:1px solid #e2e6e9;border-radius:9px;padding:15px;margin:12px 0;background:#fff}.admin-variant-card-heading{display:flex;align-items:center;justify-content:space-between;margin-bottom:13px;font-size:12px}.admin-variant-card-heading small{color:var(--red)}.admin-remove-variant{border:0;background:#fff0f0;color:var(--red);border-radius:4px;padding:6px 9px;font-size:10px;font-weight:700;cursor:pointer}.admin-variant-fields{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.admin-variant-fields label{display:flex;flex-direction:column;gap:6px;font-size:10px;font-weight:700;color:#59646e}.admin-variant-fields input:not([type=checkbox]):not([type=color]),.admin-variant-fields textarea{width:100%;border:1px solid #dfe4e8;border-radius:5px;padding:9px 10px;min-height:37px;font:inherit;font-weight:400;color:var(--ink)}.admin-variant-fields input[type=color]{width:100%;height:37px;border:1px solid #dfe4e8;border-radius:5px;background:#fff;padding:3px}.admin-variant-fields textarea{resize:vertical}.admin-variant-fields small{font-weight:400;color:#929ba3}.admin-variant-fields .admin-check{flex-direction:row;align-items:center}.admin-variant-video-action{margin-top:-4px}.admin-media-preview{display:flex;gap:10px;flex-wrap:wrap}.admin-media-thumb{position:relative;width:94px;display:flex;flex-direction:column;gap:5px}.admin-media-thumb img,.admin-video-preview{width:94px;height:75px;object-fit:contain;background:#f5f6f7;border:1px solid #e3e7ea;border-radius:5px}.admin-video-preview{display:grid;place-items:center;color:var(--red);font-size:21px}.admin-video-preview small{font-size:8px}.admin-media-thumb>button{position:absolute;right:3px;top:3px;border:0;border-radius:50%;width:20px;height:20px;background:#252e36;color:white;cursor:pointer}.admin-media-thumb>small{font-size:9px;color:#87919a}.admin-image-preview{display:flex;align-items:center;gap:10px}.admin-image-preview img{width:100px;height:75px;object-fit:contain;background:#f5f6f7;border-radius:5px}@media(max-width:760px){.admin-variant-builder-heading{flex-direction:column}.admin-variant-fields{grid-template-columns:1fr}.admin-variant-fields .span-2{grid-column:span 1}}
</style>
