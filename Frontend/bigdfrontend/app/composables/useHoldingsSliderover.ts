export const useHoldingsSliderover = () => {
  const isOpen = useState<boolean>(
    'holdings-slideover-open',
    () => false
  )

  return {
    isOpen
  }
}

