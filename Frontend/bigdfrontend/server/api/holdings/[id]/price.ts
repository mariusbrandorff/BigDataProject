import type { HoldingType, HoldingPrice } from "~/types"
import { topicRoutes } from "~~/server/utils/topicRoutes"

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

    const records = await $fetch<HoldingPrice[]>(
        `${config.public.apiBase}${topicRoutes[type]}/${encodeURIComponent(id)}/history`
    )

    return records
})
