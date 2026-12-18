import { HoldingType, Holding } from "~/types"
import { topicRoutes } from "~~/server/utils/topicRoutes"

export default defineEventHandler(async (event) => {
    const config = useRuntimeConfig(event)

    const types: HoldingType[] = ['stock', 'cs', 'pokemon']

    // Iterates through all types and thus gets all holdings
    const records = await Promise.all(
        types.map(type =>
            $fetch<Holding[]>(
                `${config.apiBase}/${topicRoutes[type]}/`
            )
        )
    )
    
    const holdings: Holding[] = records.flat()
    
    return holdings
})

