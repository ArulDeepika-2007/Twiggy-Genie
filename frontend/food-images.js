// Restaurant photos illustrate the cuisine. Dish photos are assigned separately
// so a cuisine photo never silently becomes a photo of an unrelated dish.
export const restaurantPhotos = {
  "South Indian": ["south-indian"],
  "North Indian": ["north-indian", "curry", "curry-alt", "feast", "thali"],
  "Biryani": ["biryani", "hero"],
  "Chinese": ["chinese", "rice"],
  "Street Food": ["street-food", "street-alt"],
  "Seafood": ["seafood", "seafood-alt"],
  "Healthy": ["healthy"],
  "Desserts": ["desserts", "dessert-alt", "dessert-ice"],
};

// These are illustrative close matches, not verified photographs of the menu
// dishes. Keep a single assignment per dish and leave unmatched dishes unassigned.
export const dishPhotos = {
  "Hyderabadi Chicken Biryani": "biryani",
  "Mutton Biryani": "hero",
  "Butter Chicken": "curry-alt",
  "Paneer Butter Masala": "thali",
  "Rogan Josh": "feast",
  "Egg Fried Rice": "rice",
};

// Each group also selects a distinct illustration for dishes without a photo.
export const dishGroups = {
  "Aloo Paratha": "flatbread", "Chole Bhature": "flatbread",
  "Mysore Masala Dosa": "dosa", "Masala Dosa": "dosa",
  "Idli Sambar": "steamed", "Medu Vada": "steamed", "Rava Upma": "grain",
  "Veg Thali (Coastal)": "thali", "Lemon Rice": "grain", "Jeera Rice": "grain",
  "Millet Khichdi": "grain", "Schezwan Fried Rice": "grain", "Egg Fried Rice": "grain",
  "Hyderabadi Chicken Biryani": "grain", "Mutton Biryani": "grain", "Egg Biryani": "grain",
  "Paneer Biryani": "grain", "Veg Dum Biryani": "grain",
  "Butter Chicken": "curry", "Chettinad Chicken": "curry", "Dal Makhani": "curry",
  "Kadai Paneer": "curry", "Paneer Butter Masala": "curry", "Rogan Josh": "curry",
  "Crab Masala": "seafood", "Prawn Curry": "seafood", "Fish Fry": "seafood",
  "Chilli Paneer": "stirfry", "Veg Manchurian": "stirfry", "Kung Pao Chicken": "stirfry",
  "Veg Hakka Noodles": "noodles", "Chicken Kathi Roll": "flatbread",
  "Bhel Puri": "chaat", "Dabeli": "chaat", "Pani Puri": "chaat", "Pav Bhaji": "chaat",
  "Sprouts Chaat": "chaat", "Vada Pav": "chaat",
  "Grilled Chicken Bowl": "salad", "Paneer Tikka Salad": "salad", "Quinoa Salad": "salad",
  "Chocolate Brownie": "sweet", "Fruit Custard": "sweet", "Gulab Jamun": "sweet",
  "Peanut Chikki": "sweet", "Rasmalai": "sweet",
};

export function baseDishName(name) {
  return String(name).trim().replace(/\s+\((Regular|Special|Combo|Large)\)$/i, "");
}

export function dishImage(name) {
  const base = baseDishName(name);
  return { photo: dishPhotos[base] || null, group: dishGroups[base] || "thali" };
}

export function restaurantPhoto(restaurant) {
  const choices = restaurantPhotos[restaurant.cuisine] || [];
  if (!choices.length) return null;
  const number = Number(String(restaurant.id).replace(/\D/g, "")) || 0;
  return choices[(number + Math.floor(number / 6)) % choices.length];
}

export function illustration(group) {
  // Decorative line drawings make missing photos explicit without suggesting
  // that an unrelated stock photograph is the dish being ordered.
  const shapes = {
    grain: '<path d="M20 49q12-16 30-8t30 8M19 55h62q-5 24-31 24T19 55Z"/><path d="m34 41 4-5m8 3 4-7m8 8 4-5m7 9 4-4"/>',
    curry: '<ellipse cx="50" cy="49" rx="31" ry="12"/><path d="M19 50q4 29 31 29t31-29M32 46l8 3m8-7 9 3m6 5 7-2"/>',
    dosa: '<path d="m17 61 46-29 20 25-49 15Z M63 32l-8 28 28-3M20 75q30 13 63-9"/>',
    steamed: '<ellipse cx="50" cy="65" rx="34" ry="12"/><ellipse cx="36" cy="49" rx="15" ry="10"/><ellipse cx="60" cy="45" rx="15" ry="10"/><ellipse cx="52" cy="60" rx="15" ry="10"/>',
    flatbread: '<ellipse cx="50" cy="53" rx="34" ry="22"/><path d="m24 54 13-8m5 19 15-10m5-16 11 8"/>',
    seafood: '<path d="M19 51q23-24 48 0-25 24-48 0Zm48 0 15-13v26Z"/><circle cx="31" cy="48" r="2"/>',
    stirfry: '<path d="M19 48h61q-5 30-31 30T19 48Zm61 2 10-5M31 43l8-7 8 7m8 0 8-8 8 8"/>',
    noodles: '<path d="M19 52h62q-6 26-31 26T19 52Zm13-3q-8-14 5-14t9 14m4 0q-7-20 7-17t8 17m-2 0 13-22"/>',
    chaat: '<ellipse cx="50" cy="67" rx="33" ry="10"/><circle cx="34" cy="49" r="10"/><circle cx="53" cy="42" r="11"/><circle cx="67" cy="55" r="10"/><circle cx="45" cy="60" r="9"/>',
    salad: '<path d="M19 53h62q-5 26-31 26T19 53Zm31-3q-25-4-23-22 22 0 23 22Zm2 0q0-23 24-24 1 21-24 24Z"/>',
    sweet: '<path d="m23 54 29-19 26 15-28 19Zm0 0v14l27 15 28-19V50M50 69v14M32 59l18 10 20-13"/>',
    thali: '<circle cx="50" cy="53" r="32"/><circle cx="38" cy="42" r="10"/><circle cx="61" cy="41" r="9"/><circle cx="51" cy="64" r="12"/>',
  };
  return '<span class="dish-illustration dish-' + (Object.hasOwn(shapes, group) ? group : "thali") + '" aria-hidden="true">' +
    '<svg viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">' +
    (shapes[group] || shapes.thali) + '</svg><small>Illustration</small></span>';
}
