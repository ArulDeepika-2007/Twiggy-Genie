import { dishImage, illustration, restaurantPhoto, mealCategories } from "./food-images.js";

const $ = (selector) => document.querySelector(selector);
const icons = {
  pin: '<path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
  bag: '<path d="M5 8h14l1 13H4L5 8Z"/><path d="M9 9V6a3 3 0 0 1 6 0v3"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
  arrow: '<path d="M4 12h15m-6-6 6 6-6 6"/>',
  back: '<path d="M20 12H5m6-6-6 6 6 6"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>',
  sort: '<path d="M4 7h16M7 12h10m-7 5h4"/>',
  star: '<path d="m12 3 2.8 5.8 6.4.9-4.6 4.5 1.1 6.3L12 17.5l-5.7 3 1.1-6.3L2.8 9.7l6.4-.9L12 3Z"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="2"/><rect x="14" y="3" width="7" height="7" rx="2"/><rect x="3" y="14" width="7" height="7" rx="2"/><rect x="14" y="14" width="7" height="7" rx="2"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
};
const icon = (name) => '<span class="icon" aria-hidden="true"><svg viewBox="0 0 24 24">' + (icons[name] || "") + '</svg></span>';
document.querySelectorAll("[data-icon]").forEach((node) => { node.innerHTML = '<svg viewBox="0 0 24 24">' + (icons[node.dataset.icon] || "") + '</svg>'; });
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const money = (value) => new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(value);
const cuisines = [
  ["All cuisines", ""], ["South Indian", "masala-dosa"], ["North Indian", "butter-chicken"],
  ["Biryani", "hyderabadi-chicken-biryani"], ["Chinese", "veg-hakka-noodles"], ["Street Food", "pani-puri"],
  ["Seafood", "fish-fry"], ["Healthy", "quinoa-salad"], ["Desserts", "rasmalai"],
];
const photo = (name) => "/static/assets/" + name + ".webp";
function dishVisual(dish) {
  const visual = dish.catalog_version === 2
    ? { photo: /^D\d{4}$/.test(dish.image || "") ? dish.image : null, group: "thali" }
    : dishImage(dish.name);
  return visual.photo
    ? '<img loading="lazy" src="' + photo(visual.photo) + '" alt="">'
    : illustration(visual.group, dish.name);
}
let apiBase = "";
let restaurants = [];
let city = "Bengaluru";
let category = "All cuisines";
let search = "";
let sort = "recommended";
let limit = 8;
let currentRestaurant = null;
let currentMenu = [];
let menuDiet = "all";
let menuMeal = "all";
let menuCuisine = "all";
let verifiedCount = 0;
let distances = new Map();
let menuRequest = 0;
let cart = null;
let cartInfo = null;
let cartMode = "items";
let pendingAdd = null;
let mutating = false;
let toastTimer;
const storageKey = "twiggy-cart-v1";
const menuCache = new Map();
const cartDialog = $("#cart-dialog");
const switchDialog = $("#switch-dialog");

async function api(path, data) {
  const response = await fetch(apiBase + path, {
    method: data === undefined ? "GET" : "POST",
    headers: data === undefined ? { Accept: "application/json" } : { "Content-Type": "application/json", Accept: "application/json" },
    ...(data === undefined ? {} : { body: JSON.stringify(data) }),
  });
  const body = await response.json().catch(() => null);
  if (!response.ok || body === null) throw new Error(body?.error || "The service could not complete your request.");
  return body;
}
function toast(message) {
  $("#toast").textContent = message;
  $("#toast").classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("visible"), 3000);
}
function stateBox(title, message, action = "") {
  return '<div class="state-box"><strong>' + esc(title) + '</strong><span>' + esc(message) + '</span>' + action + '</div>';
}
function renderCategories() {
  $("#categories").innerHTML = cuisines.map(([name, image]) =>
    '<button type="button" class="category-button" data-category="' + esc(name) + '" aria-pressed="' + (category === name) + '">' +
    '<span class="category-thumb">' + (image ? '<img src="' + photo(image) + '" alt="" loading="lazy">' : icon("grid")) +
    '</span><span>' + esc(name) + '</span></button>').join("");
}
function renderRestaurants() {
  const q = search.toLowerCase().trim();
  let list = restaurants.filter((r) => r.city === city && (category === "All cuisines" || r.cuisine === category) &&
    (!q || (r.name + " " + r.cuisine + " " + r.city).toLowerCase().includes(q)));
  if (sort === "distance") list.sort((a, b) => (distances.get(a.id) ?? Infinity) - (distances.get(b.id) ?? Infinity) || a.id.localeCompare(b.id));
  else if (sort === "rating") list.sort((a, b) => b.rating - a.rating || a.name.localeCompare(b.name));
  else if (sort === "name") list.sort((a, b) => a.name.localeCompare(b.name));
  else list.sort((a, b) => Number(b.is_open) - Number(a.is_open) || a.id.localeCompare(b.id));
  $("#restaurant-count").textContent = list.length + " " + (list.length === 1 ? "kitchen" : "kitchens") + " in " + city;
  const results = $("#restaurant-results");
  if (!list.length) {
    results.innerHTML = stateBox("No restaurants found", "Try another cuisine, city or search term.",
      '<button class="secondary-button" data-action="reset-filters">Clear filters</button>');
  } else {
    results.innerHTML = '<div class="restaurant-grid">' + list.slice(0, limit).map((r) =>
      '<article class="restaurant-card"><a class="card-link" href="#/restaurant/' + encodeURIComponent(r.id) + '">' +
      '<div class="card-photo">' + (restaurantPhoto(r, restaurants) ? '<img src="' + photo(restaurantPhoto(r, restaurants)) + '" alt="" loading="lazy">' : illustration("thali")) +
      '<span class="photo-label">' + esc(r.cuisine) + '</span><span class="rating-pill">' + icon("star") + esc(r.rating.toFixed(1)) + '</span></div>' +
      '<div class="card-body"><h3>' + esc(r.name) + '</h3><div class="card-meta">' + icon("pin") + esc(r.city) +
      (distances.has(r.id) ? ' · ' + distances.get(r.id).toFixed(1) + ' km straight-line' : '') +
      ' <span>·</span> Price band ' + esc(r.price_band) + '</div><div class="card-footer"><span class="availability ' +
      (r.is_open ? "" : "closed") + '">' + (r.is_open ? "Demo open" : "Demo closed") + '</span><span>View menu ' +
      icon("arrow") + '</span></div></div></a></article>').join("") + '</div>';
  }
  $("#load-more").hidden = list.length <= limit;
}
function renderCities() {
  const cities = [...new Set(restaurants.map((r) => r.city))].sort();
  if (!cities.includes(city)) city = cities[0] || city;
  $("#city-select").innerHTML = cities.map((c) => '<option' + (c === city ? " selected" : "") + '>' + esc(c) + '</option>').join("");
  $("#location-label").textContent = city;
}
async function loadRestaurants() {
  $("#restaurant-results").innerHTML = stateBox("Loading kitchens", "Fetching restaurants…");
  try {
    restaurants = await api("/restaurants");
    if (!Array.isArray(restaurants)) throw new Error("Unexpected restaurant response.");
    renderCities();
    renderCategories();
    renderRestaurants();
  } catch (error) {
    $("#restaurant-results").innerHTML = stateBox("Could not load restaurants", error.message,
      '<button class="secondary-button" data-action="retry-restaurants">Try again</button>');
  }
}
async function getMenu(id) {
  if (!menuCache.has(id)) {
    const menu = await api("/restaurants/" + encodeURIComponent(id) + "/menu");
    if (!Array.isArray(menu)) throw new Error("Unexpected menu response.");
    menuCache.set(id, menu);
  }
  return menuCache.get(id);
}
function renderMenu(r, menu) {
  const content = $("#menu-content");
  const filtered = menu.filter((d) => (menuDiet === "all" || d.veg_type === menuDiet)
    && (menuMeal === "all" || mealCategories(d).includes(menuMeal))
    && (menuCuisine === "all" || (d.cuisine || r.cuisine) === menuCuisine));
  const options = (values, selected) => ["all", ...values].map((value) =>
    '<option value="' + esc(value) + '"' + (selected === value ? " selected" : "") + '>' +
    esc(value === "all" ? "All" : value) + '</option>').join("");
  const meals = [...new Set(menu.flatMap(mealCategories))].sort();
  const menuCuisines = [...new Set(menu.map((d) => d.cuisine || r.cuisine))].sort();
  content.innerHTML =
    '<div class="menu-banner">' + (restaurantPhoto(r, restaurants) ? '<img src="' + photo(restaurantPhoto(r, restaurants)) + '" alt="">' : '') +
    '<div class="menu-header"><div class="eyebrow">' + esc(r.cuisine) + ' · ' + esc(r.city) + '</div><h2>' + esc(r.name) + '</h2>' +
    '<p>' + esc(r.rating.toFixed(1)) + ' / 5 · ' + (r.is_open ? "Demo open" : "Demo closed") + ' · Demo hours ' + esc(r.open_hours) + '</p></div></div>' +
    '<div class="section-heading" style="margin-top:27px"><div><div class="eyebrow section-kicker">THE KITCHEN</div><h2>Menu</h2>' +
    '<p class="section-note">' + filtered.length + ' of ' + menu.length + ' dishes · Photos and illustrations are representative</p></div></div>' +
    '<div class="menu-filters"><label>Diet<select data-menu-filter="diet">' + options(["veg", "nonveg", "egg"], menuDiet) + '</select></label>' +
    '<label>Meal<select data-menu-filter="meal">' + options(meals, menuMeal) + '</select></label>' +
    '<label>Cuisine<select data-menu-filter="cuisine">' + options(menuCuisines, menuCuisine) + '</select></label></div>' +
    (filtered.length ? '<div class="menu-grid">' + filtered.map((d) =>
      '<article class="menu-item"><div class="menu-photo">' + dishVisual(d) + '</div>' +
      '<div class="menu-details"><h3>' + esc(d.name) + '</h3><p>' + esc(d.veg_type === "nonveg" ? "Non-veg" : d.veg_type === "egg" ? "Egg" : "Vegetarian") +
      (d.description ? '</p><p>' + esc(d.description) : "") +
      ' · ' + icon("clock") + ' ' + esc(d.prep_minutes) + ' min demo prep' +
      (typeof d.rating === "number" && Number.isFinite(d.rating) && d.rating >= 0 ? ' · ' + esc(d.rating.toFixed(1)) + ' ★' : ' · Unrated') + '</p><div class="menu-price">' + money(d.price) + '</div></div>' +
      '<button class="add-button" data-add="' + esc(d.id) + '"' + (r.is_open ? "" : " disabled") + '>' + (r.is_open ? "+ Add" : "Closed") + '</button></article>').join("") + '</div>' :
      stateBox("No matching dishes", "Try changing the menu filters."));
}
async function route() {
  const match = location.hash.match(/^#\/restaurant\/([^/]+)$/);
  $("#discover-view").hidden = !!match;
  $("#menu-view").hidden = !match;
  if (!match) {
    currentRestaurant = null;
    currentMenu = [];
    if (location.hash === "#restaurants") $("#restaurants").scrollIntoView({ behavior: "smooth" });
    return;
  }
  const token = ++menuRequest;
  menuDiet = "all"; menuMeal = "all"; menuCuisine = "all";
  window.scrollTo({ top: 0 });
  $("#menu-content").innerHTML = stateBox("Loading menu", "Fetching dishes from the kitchen…");
  try {
    const id = decodeURIComponent(match[1]);
    const restaurant = restaurants.find((r) => r.id === id);
    if (!restaurant) throw new Error("Restaurant not found.");
    const menu = await getMenu(id);
    if (token !== menuRequest || location.hash !== match[0]) return;
    currentRestaurant = restaurant;
    currentMenu = menu;
    renderMenu(restaurant, menu);
  } catch (error) {
    if (token === menuRequest) $("#menu-content").innerHTML = stateBox("Could not load menu", error.message,
      '<button class="secondary-button" data-action="retry-menu">Try again</button>');
  }
}
function saveCart() {
  try {
    if (cart) sessionStorage.setItem(storageKey, JSON.stringify({ id: cart.cart_id, restaurantId: cartInfo.id, restaurantName: cartInfo.name, cuisine: cartInfo.cuisine }));
    else sessionStorage.removeItem(storageKey);
  } catch { /* Session storage may be unavailable. */ }
  $("#cart-count").textContent = cart ? cart.items.reduce((sum, i) => sum + i.quantity, 0) : 0;
}
async function restoreCart() {
  try {
    const saved = JSON.parse(sessionStorage.getItem(storageKey) || "null");
    if (!saved) return;
    const summary = await api("/carts/" + encodeURIComponent(saved.id));
    cart = summary;
    cartInfo = { id: saved.restaurantId, name: saved.restaurantName, cuisine: saved.cuisine };
    saveCart();
  } catch {
    cart = null; cartInfo = null; saveCart();
  }
}
function renderCart() {
  const target = $("#cart-content");
  if (!cart || !cart.items.length) {
    target.innerHTML = stateBox("Your cart is empty", "Explore a kitchen and add a dish to get started.",
      '<button class="secondary-button" data-action="close-cart">Browse restaurants</button>');
    return;
  }
  if (cartMode === "review") {
    target.innerHTML = '<div class="eyebrow section-kicker">FINAL CHECK</div><h3>Confirm your order</h3>' +
      '<p class="checkout-note">Order from ' + esc(cartInfo.name) + ' for ' + money(cart.total) + '?</p>' +
      '<p class="checkout-note">This places a simulated order with the Twiggy Commerce API.</p>' +
      '<div class="dialog-actions"><button class="secondary-button" data-action="back-cart">Back</button>' +
      '<button class="primary-button" data-action="place-order">Confirm order</button></div>';
    return;
  }
  const dishes = menuCache.get(cartInfo.id) || [];
  target.innerHTML = '<p class="cart-restaurant">From <strong>' + esc(cartInfo.name) + '</strong></p>' +
    cart.items.map((i) => {
      const dish = dishes.find((d) => d.id === i.dish_id);
      return '<div class="cart-item"><div><strong>' + esc(dish?.name || i.dish_id) + '</strong><small>' + money(i.price * i.quantity) + '</small></div>' +
        '<div class="quantity-control"><button data-qty="-1" data-dish="' + esc(i.dish_id) + '" aria-label="Remove one">−</button>' +
        '<span>' + i.quantity + '</span><button data-qty="1" data-dish="' + esc(i.dish_id) + '" aria-label="Add one">+</button></div></div>';
    }).join("") +
    '<div class="cart-total"><span>Total</span><span>' + money(cart.total) + '</span></div>' +
    '<button class="primary-button" data-action="review-order">Review order ' + icon("arrow") + '</button>';
}
async function openCart() {
  cartMode = "items";
  if (!cartDialog.open) cartDialog.showModal();
  $("#cart-content").innerHTML = stateBox("Loading cart", "Checking your order…");
  try {
    if (cart) {
      cart = await api("/carts/" + encodeURIComponent(cart.cart_id));
      await getMenu(cartInfo.id);
      saveCart();
    }
    renderCart();
  } catch (error) {
    $("#cart-content").innerHTML = stateBox("Could not load cart", error.message,
      '<button class="secondary-button" data-action="retry-cart">Try again</button>');
  }
}
async function addDish(dishId, restaurant, replace = false) {
  if (mutating) return;
  if (cart && cart.items.length && cartInfo.id !== restaurant.id && !replace) {
    pendingAdd = { dishId, restaurant };
    switchDialog.showModal();
    return;
  }
  mutating = true;
  try {
    let cartId = cart?.cart_id;
    if (!cartId || !cartInfo || cartInfo.id !== restaurant.id || replace) {
      cartId = (await api("/carts", { profile: { city: restaurant.city } })).cart_id;
    }
    const summary = await api("/carts/" + encodeURIComponent(cartId) + "/items", { dish_id: dishId, quantity: 1 });
    cart = summary;
    cartInfo = restaurant;
    saveCart();
    toast("Added to your cart");
  } catch (error) { toast(error.message); }
  finally { mutating = false; }
}
async function changeQuantity(dishId, delta) {
  if (mutating || !cart) return;
  const item = cart.items.find((i) => i.dish_id === dishId);
  if (!item) return;
  mutating = true;
  try {
    const path = "/carts/" + encodeURIComponent(cart.cart_id);
    if (delta > 0) cart = await api(path + "/items", { dish_id: dishId, quantity: 1 });
    else {
      cart = await api(path + "/remove", { dish_id: dishId });
      if (item.quantity > 1) cart = await api(path + "/items", { dish_id: dishId, quantity: item.quantity - 1 });
    }
    saveCart(); renderCart();
  } catch (error) {
    toast(error.message);
    try { cart = await api("/carts/" + encodeURIComponent(cart.cart_id)); saveCart(); renderCart(); } catch { /* Retry by reopening. */ }
  } finally { mutating = false; }
}
async function placeOrder() {
  if (mutating || !cart || cartMode !== "review") return;
  mutating = true;
  $("#cart-content").innerHTML = stateBox("Placing order", "Please wait for confirmation…");
  try {
    const order = await api("/orders", { cart_id: cart.cart_id, confirmed: true });
    if (order.status !== "placed") throw new Error("Order confirmation was not received.");
    cart = null; cartInfo = null; saveCart(); cartMode = "success";
    $("#cart-content").innerHTML = '<div class="success-mark">✓</div><h3>Order placed</h3>' +
      '<p class="checkout-note">Your order is confirmed.</p><p class="checkout-note">Order reference ' + esc(order.order_id) + '</p>' +
      '<button class="primary-button" data-action="close-cart">Continue browsing</button>';
  } catch (error) {
    cartMode = "items";
    $("#cart-content").innerHTML = stateBox("Order confirmation unavailable", error.message,
      '<button class="secondary-button" data-action="retry-cart">Check cart</button>');
  } finally { mutating = false; }
}
document.addEventListener("click", (event) => {
  const cat = event.target.closest("[data-category]");
  if (cat) { category = cat.dataset.category; limit = 8; renderCategories(); renderRestaurants(); return; }
  const add = event.target.closest("[data-add]");
  if (add && currentRestaurant) { addDish(add.dataset.add, currentRestaurant); return; }
  const qty = event.target.closest("[data-qty]");
  if (qty) { changeQuantity(qty.dataset.dish, Number(qty.dataset.qty)); return; }
  const action = event.target.closest("[data-action]")?.dataset.action;
  if (action === "reset-filters") {
    category = "All cuisines"; search = ""; $("#search-input").value = ""; limit = 8; renderCategories(); renderRestaurants();
  } else if (action === "retry-restaurants") loadRestaurants().then(route);
  else if (action === "retry-menu") route();
  else if (action === "retry-cart") openCart();
  else if (action === "close-cart") cartDialog.close();
  else if (action === "review-order") { cartMode = "review"; renderCart(); }
  else if (action === "back-cart") { cartMode = "items"; renderCart(); }
  else if (action === "place-order") placeOrder();
});
$("#open-cart").addEventListener("click", openCart);
$("#close-cart").addEventListener("click", () => cartDialog.close());
$("#cancel-switch").addEventListener("click", () => { pendingAdd = null; switchDialog.close(); });
$("#confirm-switch").addEventListener("click", () => {
  const next = pendingAdd; pendingAdd = null; switchDialog.close();
  if (next) addDish(next.dishId, next.restaurant, true);
});
function selectCity(nextCity) {
  city = nextCity; limit = 8; category = "All cuisines"; search = ""; $("#search-input").value = "";
  $("#city-select").value = city;
  $("#location-label").textContent = city;
  renderCategories(); renderRestaurants();
  if (location.hash.startsWith("#/restaurant/")) location.hash = "#/";
}
$("#open-location").addEventListener("click", () => {
  $("#city-select").value = city;
  $("#location-dialog").showModal();
});
$("#close-location").addEventListener("click", () => $("#location-dialog").close());
$("#location-form").addEventListener("submit", (event) => {
  event.preventDefault();
  distances.clear();
  $("#sort-select option[value=distance]").disabled = true;
  if (sort === "distance") { sort = "recommended"; $("#sort-select").value = sort; }
  selectCity($("#city-select").value);
  $("#location-dialog").close();
  $("#location-status").textContent = "Browsing by city. Address stays in this page.";
});
$("#use-location").addEventListener("click", async () => {
  const status = $("#location-status");
  if (!verifiedCount) {
    status.textContent = "Distance sorting is unavailable because restaurant coordinates have not been verified. Choose a city instead.";
    return;
  }
  if (!navigator.geolocation) { status.textContent = "Location is unavailable. Choose a city instead."; return; }
  status.textContent = "Waiting for location permission…";
  navigator.geolocation.getCurrentPosition(async ({ coords }) => {
    try {
      const data = await api("/restaurants/nearby", { lat: coords.latitude, lng: coords.longitude });
      if (!data.restaurants.length) throw new Error("No verified restaurant locations are available.");
      distances = new Map(data.restaurants.map(({ restaurant, distance_km }) => [restaurant.id, distance_km]));
      $("#sort-select option[value=distance]").disabled = false;
      sort = "distance"; $("#sort-select").value = sort;
      selectCity(data.restaurants[0].restaurant.city);
      status.textContent = "Showing straight-line distances for verified locations only.";
      $("#location-dialog").close();
    } catch (error) { status.textContent = error.message + " Choose a city instead."; }
  }, () => { status.textContent = "Location permission was denied or unavailable. Choose a city and enter an address if desired."; },
  { enableHighAccuracy: false, timeout: 10000, maximumAge: 0 });
});
document.addEventListener("change", (event) => {
  const filter = event.target.dataset.menuFilter;
  if (!filter || !currentRestaurant) return;
  if (filter === "diet") menuDiet = event.target.value;
  if (filter === "meal") menuMeal = event.target.value;
  if (filter === "cuisine") menuCuisine = event.target.value;
  renderMenu(currentRestaurant, currentMenu);
  $('[data-menu-filter="' + filter + '"]').focus();
});
$("#sort-select").addEventListener("change", (event) => { sort = event.target.value; renderRestaurants(); });
$("#search-form").addEventListener("submit", (event) => {
  event.preventDefault(); search = $("#search-input").value.trim(); category = "All cuisines"; limit = 8;
  renderCategories(); renderRestaurants(); $("#restaurants").scrollIntoView({ behavior: "smooth" });
});
$("#load-more").addEventListener("click", () => { limit += 8; renderRestaurants(); });
window.addEventListener("hashchange", route);
async function start() {
  renderCategories();
  try {
    const response = await fetch("/ui-config");
    if (response.ok) apiBase = (await response.json()).apiBaseUrl || "";
  } catch { /* Same-origin API is the default. */ }
  apiBase = apiBase.replace(/\/$/, "");
  try { verifiedCount = (await api("/locations/capabilities")).verified_count || 0; } catch { verifiedCount = 0; }
  await loadRestaurants();
  await restoreCart();
  await route();
}
start();
