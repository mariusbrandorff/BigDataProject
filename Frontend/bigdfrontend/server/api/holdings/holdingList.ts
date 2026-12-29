import { HoldingType, Holding } from "~/types"
import { topicRoutes } from "~~/server/utils/topicRoutes"

export default defineEventHandler(async (event) => {
    console.log("HOLDINGS INDEX CONTROLLER REACHED!")
    const config = useRuntimeConfig(event)

    const types: HoldingType[] = ['stocks', 'cs', 'pokemon']

    // Iterates through all types and thus gets all holdings
    const records = await Promise.all(
        types.map(async type => {
            const it = (await $fetch<{id: string, identifier: string, topic: string}[]>(
                `${config.public.apiBase}${topicRoutes[type]}/`
            )).map<Holding>(
				h => {
					return {id: h.id, name: h.identifier, type}
				}
			)
			return it;
		}
        )
    )
    
    const holdings: Holding[] = records.flat()
    
    return holdings
})

