// Cuisine-specific restaurant photography and separately assigned menu photos.
export const restaurantPhotos = {
  "South Indian": [
    "masala-dosa",
    "idli-sambar",
    "mysore-masala-dosa",
    "medu-vada",
    "rava-upma",
    "veg-thali-coastal"
  ],
  "North Indian": [
    "butter-chicken",
    "dal-makhani",
    "kadai-paneer",
    "paneer-butter-masala",
    "rogan-josh",
    "aloo-paratha",
    "chole-bhature"
  ],
  "Biryani": [
    "hyderabadi-chicken-biryani",
    "mutton-biryani",
    "egg-biryani",
    "paneer-biryani",
    "veg-dum-biryani"
  ],
  "Chinese": [
    "veg-hakka-noodles",
    "egg-fried-rice",
    "schezwan-fried-rice",
    "chilli-paneer",
    "kung-pao-chicken",
    "veg-manchurian"
  ],
  "Street Food": [
    "pani-puri",
    "bhel-puri",
    "vada-pav",
    "pav-bhaji",
    "dabeli",
    "chicken-kathi-roll"
  ],
  "Seafood": [
    "fish-fry",
    "prawn-curry",
    "crab-masala"
  ],
  "Healthy": [
    "quinoa-salad",
    "grilled-chicken-bowl"
  ],
  "Desserts": [
    "gulab-jamun",
    "rasmalai",
    "chocolate-brownie",
    "fruit-custard",
    "peanut-chikki"
  ]
};

export const dishPhotos = {
  "Aloo Paratha": "aloo-paratha",
  "Chole Bhature": "chole-bhature",
  "Idli Sambar": "idli-sambar",
  "Masala Dosa": "masala-dosa",
  "Medu Vada": "medu-vada",
  "Mysore Masala Dosa": "mysore-masala-dosa",
  "Rava Upma": "rava-upma",
  "Egg Biryani": "egg-biryani",
  "Jeera Rice": "jeera-rice",
  "Lemon Rice": "lemon-rice",
  "Millet Khichdi": "millet-khichdi",
  "Paneer Biryani": "paneer-biryani",
  "Veg Dum Biryani": "veg-dum-biryani",
  "Veg Thali (Coastal)": "veg-thali-coastal",
  "Chettinad Chicken": "chettinad-chicken",
  "Dal Makhani": "dal-makhani",
  "Kadai Paneer": "kadai-paneer",
  "Grilled Chicken Bowl": "grilled-chicken-bowl",
  "Crab Masala": "crab-masala",
  "Fish Fry": "fish-fry",
  "Prawn Curry": "prawn-curry",
  "Chilli Paneer": "chilli-paneer",
  "Kung Pao Chicken": "kung-pao-chicken",
  "Schezwan Fried Rice": "schezwan-fried-rice",
  "Veg Hakka Noodles": "veg-hakka-noodles",
  "Veg Manchurian": "veg-manchurian",
  "Bhel Puri": "bhel-puri",
  "Chicken Kathi Roll": "chicken-kathi-roll",
  "Dabeli": "dabeli",
  "Pani Puri": "pani-puri",
  "Pav Bhaji": "pav-bhaji",
  "Vada Pav": "vada-pav",
  "Quinoa Salad": "quinoa-salad",
  "Chocolate Brownie": "chocolate-brownie",
  "Fruit Custard": "fruit-custard",
  "Gulab Jamun": "gulab-jamun",
  "Peanut Chikki": "peanut-chikki",
  "Rasmalai": "rasmalai",
  "Hyderabadi Chicken Biryani": "hyderabadi-chicken-biryani",
  "Mutton Biryani": "mutton-biryani",
  "Butter Chicken": "butter-chicken",
  "Paneer Butter Masala": "paneer-butter-masala",
  "Rogan Josh": "rogan-josh",
  "Egg Fried Rice": "egg-fried-rice"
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

// The original seed predates meal categories. Classify its base dishes for browsing.
const mealGroups = {
  Breakfast: ["Aloo Paratha", "Idli Sambar", "Masala Dosa", "Medu Vada", "Mysore Masala Dosa", "Rava Upma"],
  Snack: ["Bhel Puri", "Chilli Paneer", "Chicken Kathi Roll", "Chole Bhature", "Dabeli", "Medu Vada", "Pani Puri", "Pav Bhaji", "Sprouts Chaat", "Vada Pav", "Veg Manchurian"],
  Dessert: ["Chocolate Brownie", "Fruit Custard", "Gulab Jamun", "Peanut Chikki", "Rasmalai"],
};

export function mealCategory(dish) {
  if (dish.meal_category) return dish.meal_category;
  const name = baseDishName(dish.name);
  return Object.entries(mealGroups).find(([, names]) => names.includes(name))?.[0] || "Lunch";
}

export function mealCategories(dish) {
  if (Array.isArray(dish.meal_categories)) return dish.meal_categories;
  const category = mealCategory(dish);
  return category === "Lunch" ? ["Lunch", "Dinner"] : [category];
}

export function restaurantPhoto(restaurant, restaurants) {
  const choices = restaurantPhotos[restaurant.cuisine] || [];
  if (!choices.length) return null;
  // Rotate through a cuisine's photos in stable ID order. Filtering or sorting
  // the visible cards should not change their photos.
  const peers = restaurants.filter((item) => item.cuisine === restaurant.cuisine)
    .sort((a, b) => a.id.localeCompare(b.id));
  const index = Math.max(0, peers.findIndex((item) => item.id === restaurant.id));
  return choices[index % choices.length];
}

export function illustration(group, name = "Food") {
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
  const label = String(name).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  return '<span class="dish-illustration dish-' + (Object.hasOwn(shapes, group) ? group : "thali") + '" role="img" aria-label="Illustration of ' + label + '">' +
    '<svg aria-hidden="true" focusable="false" viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">' +
    (shapes[group] || shapes.thali) + '</svg><small aria-hidden="true">Illustration</small></span>';
}
