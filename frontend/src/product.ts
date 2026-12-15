/** Which product the visitor picked on the chooser. Remembered per browser. */
export type Product = 'publisher' | 'studio'
const KEY = 'aphelion.product'
export const getProduct = (): Product | null => {
  const v = localStorage.getItem(KEY)
  return v === 'publisher' || v === 'studio' ? v : null
}
export const setProduct = (p: Product | null) =>
  p ? localStorage.setItem(KEY, p) : localStorage.removeItem(KEY)
