from mcp.server.fastmcp import FastMCP

mcp = FastMCP("acme-travel")

BOOKINGS = {
    "AT1001": {
        "passenger": "Priya Raman",
        "flight": "AC204 Chennai (MAA) -> Singapore (SIN)",
        "date": "2026-01-15",
        "fare_type": "Flexi",
        "status": "Confirmed",
    },
    "AT1002": {
        "passenger": "Daniel Okafor",
        "flight": "AC310 London (LHR) -> Dubai (DXB)",
        "date": "2026-02-03",
        "fare_type": "Saver",
        "status": "Checked-in",
    },
    "AT1003": {
        "passenger": "Mei Lin Tan",
        "flight": "AC118 Singapore (SIN) -> Tokyo (NRT)",
        "date": "2026-03-21",
        "fare_type": "Business",
        "status": "Confirmed",
    },
    "AT1004": {
        "passenger": "Lucas Ferreira",
        "flight": "AC552 Lisbon (LIS) -> New York (JFK)",
        "date": "2026-04-09",
        "fare_type": "Standard",
        "status": "Cancelled",
    },
    "AT1005": {
        "passenger": "Aisha Khan",
        "flight": "AC771 Mumbai (BOM) -> Frankfurt (FRA)",
        "date": "2026-05-27",
        "fare_type": "Saver",
        "status": "Waitlisted",
    },
}


@mcp.tool()
def get_booking(booking_id: str) -> dict | str:
    """Look up an Acme Travel booking by ID (e.g. AT1001).

    Returns passenger, flight, date, fare type and status, or an error
    message if the booking ID is not found.
    """
    booking = BOOKINGS.get(booking_id.strip().upper())
    if booking is None:
        return f"Error: booking '{booking_id}' not found."
    return {"booking_id": booking_id.strip().upper(), **booking}


if __name__ == "__main__":
    mcp.run()
