import { HoldingType } from "~/types"
import { topicRoutes } from "~~/server/utils/topicRoutes"

type ApiPriceRecord = {
  id: string
  bid: number
  high: number
  low: number
  timestamp: string
}

export default defineEventHandler(async (event) => {
    const config = useRuntimeConfig(event)

    const id = getRouterParam(event, 'id')
    const query = getQuery(event)
    const type = query.type as HoldingType

    const types: HoldingType[] = ['stocks', 'cs', 'pokemon']


    if (!id || !type || !types.includes(type)) {
        throw createError({
            statusCode: 400,
            statusMessage: 'Missing holding ID or holding type'
        })
    }

    const records = await $fetch<ApiPriceRecord[]>(
        `${config.public.apiBase}${topicRoutes[type]}/${encodeURIComponent(id)}/history`
    )

    return records
})
