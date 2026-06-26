import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { cityApi, type City } from '@/api/city'

export const useCityStore = defineStore('city', () => {
  const cities = ref<City[]>([])
  const currentCityId = ref<number | null>(
    Number(localStorage.getItem('current_city_id')) || null
  )
  const currentCity = computed(() =>
    cities.value.find((c) => c.id === currentCityId.value) || null
  )

  async function fetchCities() {
    try {
      const res: any = await cityApi.list()
      cities.value = res.data
      // 如果没有选中城市且有可用城市，则默认选第一个
      if (!currentCityId.value && cities.value.length > 0) {
        setCurrentCity(cities.value[0].id)
      }
    } catch (error) {
      console.error('Failed to fetch cities:', error)
    }
  }

  async function setCurrentCity(cityId: number) {
    try {
      await cityApi.switchCity(cityId)
      currentCityId.value = cityId
      localStorage.setItem('current_city_id', String(cityId))
    } catch (error) {
      console.error('Failed to switch city:', error)
    }
  }

  return {
    cities,
    currentCityId,
    currentCity,
    fetchCities,
    setCurrentCity,
  }
})
