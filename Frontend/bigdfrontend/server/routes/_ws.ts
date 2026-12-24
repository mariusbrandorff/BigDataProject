import { createWebSocketProxy } from 'crossws'

const config = useRuntimeConfig()

export default defineWebSocketHandler(
    createWebSocketProxy(
        config.public.apiBase.replace(/^http/, 'ws') + '/live/'
    )    
)