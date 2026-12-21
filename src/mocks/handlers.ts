import { http } from 'msw'
export const handlers = [http.get('/api/health', () => Response.json({ status: 'ok' }))]
