import { HoldingType, Holding } from "~/types"
import { topicRoutes } from "~~/server/utils/topicRoutes"

export default defineEventHandler(async (event) => {
    console.log("HOLDINGS INDEX CONTROLLER REACHED!")
    const config = useRuntimeConfig(event)

    const types: HoldingType[] = ['stocks', 'cs', 'pokemon']

    // Iterates through all types and thus gets all holdings
    const records = await Promise.all(
        types.map(type =>
            $fetch<Holding[]>(
                `${config.public.apiBase}/${topicRoutes[type]}/`
            )
        )
    )
    
    const holdings: Holding[] = records.flat()
    
    return holdings
})

