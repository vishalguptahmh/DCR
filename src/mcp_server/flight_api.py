"""
Flight Booking API with OAuth scope enforcement.

This module provides the flight booking business logic with:
- Flight search functionality
- Booking creation and management
- Passenger validation
- Mock flight data for testing
"""

import uuid
import logging
from datetime import datetime, UTC, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

logger = logging.getLogger(__name__)


class BookingStatus(Enum):
    """Booking status enumeration."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class ClassType(Enum):
    """Flight class enumeration."""
    ECONOMY = "economy"
    PREMIUM_ECONOMY = "premium_economy"
    BUSINESS = "business"
    FIRST = "first"


@dataclass
class Flight:
    """Flight data model."""
    id: str
    airline: str
    flight_number: str
    origin: str
    destination: str
    departure_time: datetime
    arrival_time: datetime
    price: float
    available_seats: int
    aircraft_type: str
    class_type: ClassType = ClassType.ECONOMY
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = asdict(self)
        result['departure_time'] = self.departure_time.isoformat()
        result['arrival_time'] = self.arrival_time.isoformat()
        result['class_type'] = self.class_type.value
        return result


@dataclass
class Booking:
    """Booking data model."""
    id: str
    flight_id: str
    passenger_name: str
    passenger_email: str
    booking_status: BookingStatus
    booking_reference: str
    created_at: datetime
    seat_number: Optional[str] = None
    special_requests: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = asdict(self)
        result['booking_status'] = self.booking_status.value
        result['created_at'] = self.created_at.isoformat()
        return result


@dataclass
class FlightSearchRequest:
    """Flight search request model."""
    origin: str
    destination: str
    departure_date: str
    return_date: Optional[str] = None
    passengers: int = 1
    class_preference: str = "economy"


@dataclass
class BookingRequest:
    """Booking request model."""
    flight_id: str
    passenger_name: str
    passenger_email: str
    seat_preference: Optional[str] = None
    special_requests: Optional[str] = None


class FlightBookingAPI:
    """Flight booking API implementation."""
    
    def __init__(self):
        """Initialize flight booking API with mock data."""
        self.flights = self._initialize_mock_flights()
        self.bookings: Dict[str, Booking] = {}
        logger.info("Flight booking API initialized with mock data")
    
    def _initialize_mock_flights(self) -> Dict[str, Flight]:
        """Initialize mock flight data for testing."""
        base_time = datetime.now(UTC)
        
        mock_flights = [
            Flight(
                id="FL001",
                airline="Test Airways",
                flight_number="TA101",
                origin="NYC",
                destination="LAX",
                departure_time=base_time + timedelta(days=1, hours=8),
                arrival_time=base_time + timedelta(days=1, hours=13),
                price=299.99,
                available_seats=150,
                aircraft_type="Boeing 737",
                class_type=ClassType.ECONOMY
            ),
            Flight(
                id="FL002",
                airline="Test Airways",
                flight_number="TA102",
                origin="NYC",
                destination="LAX",
                departure_time=base_time + timedelta(days=1, hours=14),
                arrival_time=base_time + timedelta(days=1, hours=19),
                price=349.99,
                available_seats=120,
                aircraft_type="Boeing 737",
                class_type=ClassType.ECONOMY
            ),
            Flight(
                id="FL003",
                airline="Premium Air",
                flight_number="PA201",
                origin="NYC",
                destination="LAX",
                departure_time=base_time + timedelta(days=1, hours=10),
                arrival_time=base_time + timedelta(days=1, hours=15),
                price=899.99,
                available_seats=30,
                aircraft_type="Airbus A320",
                class_type=ClassType.BUSINESS
            ),
            Flight(
                id="FL004",
                airline="Budget Wings",
                flight_number="BW301",
                origin="LAX",
                destination="NYC",
                departure_time=base_time + timedelta(days=7, hours=9),
                arrival_time=base_time + timedelta(days=7, hours=17),
                price=259.99,
                available_seats=180,
                aircraft_type="Boeing 737",
                class_type=ClassType.ECONOMY
            ),
            Flight(
                id="FL005",
                airline="Sky Connect",
                flight_number="SC401",
                origin="CHI",
                destination="MIA",
                departure_time=base_time + timedelta(days=2, hours=12),
                arrival_time=base_time + timedelta(days=2, hours=16),
                price=189.99,
                available_seats=200,
                aircraft_type="Airbus A321",
                class_type=ClassType.ECONOMY
            ),
        ]
        
        return {flight.id: flight for flight in mock_flights}
    
    def search_flights(self, search_request: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Search for flights based on criteria.
        
        Args:
            search_request: Flight search parameters
            
        Returns:
            list: List of matching flights
        """
        origin = search_request.origin.upper()
        destination = search_request.destination.upper()
        departure_date = search_request.departure_date
        passengers = search_request.passengers
        class_preference = search_request.class_preference.lower()
        
        logger.info(f"Searching flights: {origin} -> {destination} on {departure_date}")
        
        matching_flights = []
        
        for flight in self.flights.values():
            # Check origin and destination
            if flight.origin != origin or flight.destination != destination:
                continue
            
            # Check available seats
            if flight.available_seats < passengers:
                continue
            
            # Check class preference (if specified)
            if class_preference != "any" and flight.class_type.value != class_preference:
                continue
            
            # Check departure date (simplified - would normally parse and compare dates)
            if departure_date and departure_date not in flight.departure_time.strftime("%Y-%m-%d"):
                continue
            
            matching_flights.append(flight.to_dict())
        
        logger.info(f"Found {len(matching_flights)} matching flights")
        return matching_flights
    
    def book_flight(self, booking_request: BookingRequest) -> Dict[str, Any]:
        """
        Book a flight.
        
        Args:
            booking_request: Booking request data
            
        Returns:
            dict: Booking confirmation
            
        Raises:
            ValueError: If flight not available or validation fails
        """
        flight_id = booking_request.flight_id
        passenger_name = booking_request.passenger_name
        passenger_email = booking_request.passenger_email
        
        logger.info(f"Booking flight {flight_id} for {passenger_name}")
        
        # Validate booking request
        if not self.validate_passenger_info(booking_request):
            raise ValueError("Invalid passenger information")
        
        # Check flight availability
        if not self.is_flight_available(flight_id):
            raise ValueError(f"Flight {flight_id} is not available")
        
        # Generate booking
        booking_id = str(uuid.uuid4())
        booking_reference = f"BK{uuid.uuid4().hex[:6].upper()}"
        
        booking = Booking(
            id=booking_id,
            flight_id=flight_id,
            passenger_name=passenger_name,
            passenger_email=passenger_email,
            booking_status=BookingStatus.CONFIRMED,
            booking_reference=booking_reference,
            created_at=datetime.now(UTC),
            seat_number=booking_request.seat_preference,
            special_requests=booking_request.special_requests
        )
        
        # Store booking
        self.bookings[booking_id] = booking
        
        # Update flight availability
        flight = self.flights[flight_id]
        flight.available_seats -= 1
        
        logger.info(f"Flight booked successfully: {booking_reference}")
        return booking.to_dict()
    
    def get_booking(self, booking_id: str) -> Dict[str, Any]:
        """
        Get booking details.
        
        Args:
            booking_id: Booking ID
            
        Returns:
            dict: Booking details
            
        Raises:
            ValueError: If booking not found
        """
        booking = self.bookings.get(booking_id)
        if not booking:
            raise ValueError(f"Booking {booking_id} not found")
        
        # Include flight details
        booking_dict = booking.to_dict()
        flight = self.flights.get(booking.flight_id)
        if flight:
            booking_dict['flight_details'] = flight.to_dict()
        
        return booking_dict
    
    def cancel_booking(self, booking_id: str) -> Dict[str, str]:
        """
        Cancel a booking.
        
        Args:
            booking_id: Booking ID
            
        Returns:
            dict: Cancellation result
            
        Raises:
            ValueError: If booking not found
        """
        booking = self.bookings.get(booking_id)
        if not booking:
            raise ValueError(f"Booking {booking_id} not found")
        
        if booking.booking_status == BookingStatus.CANCELLED:
            raise ValueError(f"Booking {booking_id} is already cancelled")
        
        # Update booking status
        booking.booking_status = BookingStatus.CANCELLED
        
        # Restore flight availability
        flight = self.flights.get(booking.flight_id)
        if flight:
            flight.available_seats += 1
        
        logger.info(f"Booking cancelled: {booking_id}")
        return {
            "status": "cancelled",
            "booking_id": booking_id,
            "booking_reference": booking.booking_reference,
            "cancelled_at": datetime.now(UTC).isoformat()
        }
    
    def is_flight_available(self, flight_id: str) -> bool:
        """
        Check if flight is available for booking.
        
        Args:
            flight_id: Flight ID
            
        Returns:
            bool: True if available
        """
        flight = self.flights.get(flight_id)
        if not flight:
            return False
        
        return flight.available_seats > 0
    
    def validate_passenger_info(self, booking_request: BookingRequest) -> bool:
        """
        Validate passenger information.
        
        Args:
            booking_request: Booking request data
            
        Returns:
            bool: True if valid
        """
        passenger_name = booking_request.passenger_name.strip()
        passenger_email = booking_request.passenger_email.strip()
        
        # Check required fields
        if not passenger_name or len(passenger_name) < 2:
            return False
        
        if not passenger_email or "@" not in passenger_email:
            return False
        
        return True
    
    def get_flight_details(self, flight_id: str) -> Optional[Dict[str, Any]]:
        """
        Get flight details.
        
        Args:
            flight_id: Flight ID
            
        Returns:
            dict: Flight details if found
        """
        flight = self.flights.get(flight_id)
        return flight.to_dict() if flight else None
    
    def list_bookings_for_passenger(self, passenger_email: str) -> List[Dict[str, Any]]:
        """
        List all bookings for a passenger.
        
        Args:
            passenger_email: Passenger email address
            
        Returns:
            list: List of bookings
        """
        passenger_bookings = []
        
        for booking in self.bookings.values():
            if booking.passenger_email.lower() == passenger_email.lower():
                booking_dict = booking.to_dict()
                
                # Include flight details
                flight = self.flights.get(booking.flight_id)
                if flight:
                    booking_dict['flight_details'] = flight.to_dict()
                
                passenger_bookings.append(booking_dict)
        
        return passenger_bookings
    
    def get_airport_info(self, airport_code: str) -> Dict[str, Any]:
        """
        Get airport information (mock data).
        
        Args:
            airport_code: IATA airport code
            
        Returns:
            dict: Airport information
        """
        airports = {
            "NYC": {
                "code": "NYC",
                "name": "New York City Area",
                "city": "New York",
                "country": "United States",
                "timezone": "America/New_York"
            },
            "LAX": {
                "code": "LAX",
                "name": "Los Angeles International Airport",
                "city": "Los Angeles",
                "country": "United States",
                "timezone": "America/Los_Angeles"
            },
            "CHI": {
                "code": "CHI",
                "name": "Chicago Area",
                "city": "Chicago",
                "country": "United States",
                "timezone": "America/Chicago"
            },
            "MIA": {
                "code": "MIA",
                "name": "Miami International Airport",
                "city": "Miami",
                "country": "United States",
                "timezone": "America/New_York"
            }
        }
        
        return airports.get(airport_code.upper(), {
            "code": airport_code.upper(),
            "name": f"Airport {airport_code.upper()}",
            "city": "Unknown",
            "country": "Unknown",
            "timezone": "UTC"
        })
    
    def get_booking_statistics(self) -> Dict[str, Any]:
        """
        Get booking statistics.
        
        Returns:
            dict: Booking statistics
        """
        total_bookings = len(self.bookings)
        confirmed_bookings = sum(1 for b in self.bookings.values() 
                               if b.booking_status == BookingStatus.CONFIRMED)
        cancelled_bookings = sum(1 for b in self.bookings.values() 
                               if b.booking_status == BookingStatus.CANCELLED)
        
        # Revenue calculation
        total_revenue = 0.0
        for booking in self.bookings.values():
            if booking.booking_status == BookingStatus.CONFIRMED:
                flight = self.flights.get(booking.flight_id)
                if flight:
                    total_revenue += flight.price
        
        return {
            "total_bookings": total_bookings,
            "confirmed_bookings": confirmed_bookings,
            "cancelled_bookings": cancelled_bookings,
            "total_revenue": total_revenue,
            "available_flights": len(self.flights),
            "timestamp": datetime.now(UTC).isoformat()
        }
