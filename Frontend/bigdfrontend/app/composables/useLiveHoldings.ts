import type { Holding, HoldingPrice, HoldingType, VolatilityTick } from '~/types'

interface LivePrice extends HoldingPrice {
    topic: string
}

interface LiveMessage {
    type: 'volatility' | 'events'
    value: VolatilityTick | LivePrice[]
}

const topicTypes: Record<string, HoldingType> = {
    biquote: 'stocks',
    openskin: 'cs',
    tcgdex: 'pokemon'
}

export function useLiveHoldings() {
    const volatility = ref<Record<string, VolatilityTick>>({})
    const livePrices = ref<Record<string, HoldingPrice>>({})

    let socket: WebSocket | null = null

    function getKey(type: HoldingType, id: string) {
        return `${type}:${id}`
    }

    function connect(holdings: Holding[]) {
        if (!import.meta.client) return
        if (!holdings.length) return

        socket?.close()

        // socket = new WebSocket(
        //     `${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/_ws`
        // )
        socket = new WebSocket('ws://localhost:8000/live/')

        socket.onopen = () => {
            console.log ('WebSocket connected!')

            const filter = holdings.map(holding => [
                holding.type, 
                holding.name
            ])

            console.log ('Sending the filter:', filter)

            socket?.send(JSON.stringify({
                type: 'filter',
                filter
            }))
        }

        socket.onmessage = (event) => {
            console.log ('WebSocket recieved following:', event.data)

            const message: LiveMessage = JSON.parse(event.data)
            
            if (message.type === 'volatility') {
                const tick = message.value as VolatilityTick

                const topicPrefix = tick.topic.split('_')[0]
                if (!topicPrefix) return 
                
                const type = topicTypes[topicPrefix]
                if (!type) {
                    console.warn('Unknown volatility topic for WebSocket:', tick.topic)
                    return
                } 

                volatility.value = {
                    ...volatility.value, [getKey(type, tick.id)]: tick
                }
            }

            if (message.type === 'events') {
                const ticks = message.value as LivePrice[]

                for (const tick of ticks) {
                    const topicPrefix = tick.topic.split('_')[0]
                    if (!topicPrefix) continue 
                    
                    const type = topicTypes[topicPrefix]
                    if (!type) continue 

                    const { topic, ...price } = tick

                    livePrices.value = {
                        ...livePrices.value, [getKey(type, tick.id)]: price
                    }
                }
            }
        }

        socket.onerror = (error) => {
            console.error('Error, websocket:', error)
        }

        socket.onclose = (event) => {
            console.log('Websocket has been closed:', event.code, event.reason)
        }
    }

    function disconnect() {
        socket?.close()
        socket = null
    }

    return {
        volatility,
        livePrices,
        connect,
        disconnect,
        getKey
    }
}

