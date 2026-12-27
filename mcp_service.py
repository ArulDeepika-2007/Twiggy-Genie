"""Official MCP SDK tools backed by the shared Commerce instance."""
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from commerce import Commerce, CommerceError


def invoke(method, *args, **kwargs):
    try:
        return method(*args, **kwargs)
    except CommerceError as exc:
        raise ToolError(str(exc)) from exc


def build_mcp(commerce: Commerce) -> MCPServer:
    server = MCPServer("Twiggy Commerce")

    @server.tool()
    def search_restaurants(city: str | None = None, cuisine: str | None = None) -> dict:
        """List restaurants, optionally filtered by city and cuisine."""
        return {"restaurants": invoke(commerce.search_restaurants, city, cuisine)}

    @server.tool()
    def get_menu(restaurant_id: str) -> dict:
        """Retrieve dishes for a restaurant."""
        return {"menu": invoke(commerce.get_menu, restaurant_id)}

    @server.tool()
    def create_cart(profile: dict) -> dict:
        """Create a cart for a dietary and allergen profile."""
        return {"cart_id": invoke(commerce.create_cart, profile)}

    @server.tool()
    def add_to_cart(cart_id: str, dish_id: str, quantity: int = 1) -> dict:
        """Add a dish to a cart."""
        return invoke(commerce.add_to_cart, cart_id, dish_id, quantity)

    @server.tool()
    def view_cart(cart_id: str, address: dict | None = None) -> dict:
        """View a cart, optionally including an estimated delivery time."""
        return invoke(commerce.summary, cart_id, address)

    @server.tool()
    def place_order(cart_id: str, confirmed: bool = False, address: dict | None = None) -> dict:
        """Place an order only after explicit user confirmation."""
        return invoke(commerce.place_order, cart_id, confirmed=confirmed, address=address)

    return server
