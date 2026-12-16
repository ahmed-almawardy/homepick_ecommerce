import fixture from './catalog.json'
export const models: Record<string, string> = Object.fromEntries(fixture.map((p) => [p.slug, p.kind]))
