import { HoldingType, HoldingHistory } from "~/types"
import { topicRoutes } from "~~/server/utils/topicRoutes"

export default defineEventHandler(async (event) => {
    const config = useRuntimeConfig(event)

    const id = getRouterParam(event, 'id')
    const type = getRouterParam(event, 'type') as HoldingType

    const types: HoldingType[] = ['stocks', 'cs', 'pokemon']

    if (!id || !type || !types.includes(type)) {
        throw createError({
            statusCode: 400,
            statusMessage: 'Missing holding ID or holding type'
        })
    }

    await $fetch(
        `${config.public.apiBase}/${encodeURIComponent(type)}/${encodeURIComponent(id)}`,
        {
            method: `POST`
        }
    )

})