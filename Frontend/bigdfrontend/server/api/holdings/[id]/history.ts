import { HoldingType } from "~/types"
import { topicRoutes } from "~~/server/utils/topicRoutes"

export default defineEventHandler(async (event) => {
    const config = useRuntimeConfig(event)

    const id = getRouterParam(event, 'id')
    const type = getQuery(event).type as HoldingType
    const query = getQuery(event)

    if (!id || !type) {
        throw createError({
            statusCode: 400,
            statusMessage: 'Missing holding ID or holding type'
        })
    }

    // "/{id:str}/history"
    return await $fetch(
        `${config.apiBase}${topicRoutes[type]}/${encodeURIComponent(id)}/history`, 
        {
            query: {
                from: query.from,
                to: query.to,
                source: query.source
            }
        }
    )
})
