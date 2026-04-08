"""
Signal Controller Module

This module implements the traffic signal timing logic.
Uses rule-based calculations to determine optimal green light duration
based on real-time vehicle counts.

Designed for easy integration with ML/AI models in the future.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from enum import Enum
import time
import logging

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import settings

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SignalState(Enum):
    """Traffic signal states."""
    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"


@dataclass
class SignalTiming:
    """
    Calculated signal timing recommendation.
    
    Attributes:
        green_time: Recommended green light duration in seconds
        vehicle_count: Number of vehicles used in calculation
        rule_applied: Description of the timing rule applied
        confidence: Confidence score for the recommendation (0-1)
    """
    green_time: int
    vehicle_count: int
    rule_applied: str
    confidence: float = 1.0


@dataclass
class LaneStatus:
    """
    Current status of a traffic lane.
    
    Attributes:
        lane_id: Lane identifier
        vehicle_count: Current vehicle count
        signal_state: Current signal state
        time_remaining: Seconds remaining in current state
        recommended_timing: Latest timing recommendation
    """
    lane_id: str
    vehicle_count: int
    signal_state: SignalState
    time_remaining: int
    recommended_timing: Optional[SignalTiming] = None


class SignalController:
    """
    Traffic signal timing controller.
    
    Calculates optimal green light duration based on vehicle density.
    Uses configurable rule-based logic with support for future AI integration.
    
    Example:
        controller = SignalController()
        timing = controller.calculate_green_time(15)
        print(f"Recommended: {timing.green_time} seconds")
    """
    
    def __init__(self, config=None):
        """
        Initialize the signal controller.
        
        Args:
            config: SignalTimingConfig instance (uses global settings if None)
        """
        self.config = config or settings.signal_timing
        self.timing_rules = self.config.timing_rules
        
        # Lane state tracking
        self.lane_states: Dict[str, LaneStatus] = {}
        
        logger.info("🚦 Signal Controller initialized")
        logger.info(f"📋 Timing rules: {self._format_rules()}")
    
    def _format_rules(self) -> str:
        """Format timing rules for display."""
        rules = []
        for min_v, max_v, time in self.timing_rules:
            if max_v == float('inf'):
                rules.append(f"{min_v}+ vehicles → {time}s")
            else:
                rules.append(f"{min_v}-{max_v} vehicles → {time}s")
        return ", ".join(rules)
    
    def calculate_green_time(self, vehicle_count: int) -> SignalTiming:
        """
        Calculate optimal green light duration based on vehicle count.
        
        Uses rule-based logic with configurable thresholds.
        
        Args:
            vehicle_count: Number of vehicles detected in lane
        
        Returns:
            SignalTiming with recommended duration and rule info
        """
        # Apply timing rules
        for min_vehicles, max_vehicles, green_time in self.timing_rules:
            if min_vehicles <= vehicle_count <= max_vehicles:
                rule_desc = self._describe_rule(min_vehicles, max_vehicles, green_time)
                
                return SignalTiming(
                    green_time=green_time,
                    vehicle_count=vehicle_count,
                    rule_applied=rule_desc,
                    confidence=1.0
                )
        
        # Fallback to maximum green time if no rule matches
        return SignalTiming(
            green_time=self.config.max_green_time,
            vehicle_count=vehicle_count,
            rule_applied="fallback_max",
            confidence=0.8
        )
    
    def _describe_rule(self, min_v: int, max_v: float, time: int) -> str:
        """Generate human-readable rule description."""
        if max_v == float('inf'):
            return f"high_density_{min_v}_plus"
        elif min_v == 0:
            return f"low_density_0_to_{max_v}"
        else:
            return f"medium_density_{min_v}_to_{int(max_v)}"
    
    def calculate_adaptive_timing(
        self,
        vehicle_count: int,
        vehicle_breakdown: Optional[Dict[str, int]] = None,
        historical_avg: Optional[float] = None
    ) -> SignalTiming:
        """
        Calculate adaptive green time with additional factors.
        
        Considers vehicle types and historical data for more nuanced timing.
        This method is designed for future AI model integration.
        
        Args:
            vehicle_count: Total vehicles detected
            vehicle_breakdown: Counts by vehicle type (car, bus, truck, motorcycle)
            historical_avg: Historical average vehicle count for this time
        
        Returns:
            SignalTiming with adjusted recommendation
        """
        # Start with base timing
        base_timing = self.calculate_green_time(vehicle_count)
        green_time = base_timing.green_time
        
        # Adjust for heavy vehicles (buses and trucks take longer to clear)
        if vehicle_breakdown:
            heavy_vehicles = vehicle_breakdown.get("bus", 0) + vehicle_breakdown.get("truck", 0)
            if heavy_vehicles > 0:
                # Add 2 seconds per heavy vehicle (up to 10 seconds max)
                heavy_adjustment = min(heavy_vehicles * 2, 10)
                green_time += heavy_adjustment
                logger.debug(f"🚛 Heavy vehicle adjustment: +{heavy_adjustment}s")
        
        # Adjust based on historical comparison
        if historical_avg and vehicle_count > historical_avg * 1.5:
            # 50% above average - add extra time
            green_time += 5
            logger.debug("📈 Above-average traffic: +5s")
        
        # Enforce min/max bounds
        green_time = max(self.config.min_green_time, min(green_time, self.config.max_green_time))
        
        return SignalTiming(
            green_time=green_time,
            vehicle_count=vehicle_count,
            rule_applied=f"adaptive_{base_timing.rule_applied}",
            confidence=0.9
        )
    
    def update_lane_status(
        self,
        lane_id: str,
        vehicle_count: int,
        signal_state: SignalState = SignalState.GREEN,
        time_remaining: int = 0
    ) -> LaneStatus:
        """
        Update and get current lane status.
        
        Args:
            lane_id: Lane identifier
            vehicle_count: Current vehicle count
            signal_state: Current signal state
            time_remaining: Seconds remaining in current state
        
        Returns:
            Updated LaneStatus
        """
        timing = self.calculate_green_time(vehicle_count)
        
        status = LaneStatus(
            lane_id=lane_id,
            vehicle_count=vehicle_count,
            signal_state=signal_state,
            time_remaining=time_remaining,
            recommended_timing=timing
        )
        
        self.lane_states[lane_id] = status
        return status
    
    def get_all_lane_statuses(self) -> Dict[str, LaneStatus]:
        """Get status of all tracked lanes."""
        return self.lane_states
    
    def simulate_intersection(
        self,
        lane_counts: Dict[str, int],
        cycle_time: int = 120
    ) -> Dict[str, int]:
        """
        Simulate signal timing for a full intersection.
        
        Distributes cycle time proportionally based on vehicle counts.
        
        Args:
            lane_counts: Dict mapping lane_id to vehicle count
            cycle_time: Total cycle time in seconds (default 120s)
        
        Returns:
            Dict mapping lane_id to allocated green time
        """
        total_vehicles = sum(lane_counts.values())
        
        if total_vehicles == 0:
            # Equal distribution when no vehicles
            equal_time = (cycle_time - len(lane_counts) * self.config.yellow_time) // len(lane_counts)
            return {lane: equal_time for lane in lane_counts}
        
        # Calculate proportional times
        allocations = {}
        remaining_time = cycle_time - len(lane_counts) * (self.config.yellow_time + self.config.all_red_time)
        
        for lane_id, count in lane_counts.items():
            proportion = count / total_vehicles
            green_time = int(remaining_time * proportion)
            
            # Enforce bounds
            green_time = max(self.config.min_green_time, min(green_time, self.config.max_green_time))
            allocations[lane_id] = green_time
        
        return allocations


class IntersectionSimulator:
    """
    Simulates a complete traffic intersection.
    
    Manages multiple lanes and signal phase transitions.
    Useful for demo and testing purposes.
    """
    
    def __init__(self, lane_ids: List[str] = None):
        """
        Initialize intersection simulator.
        
        Args:
            lane_ids: List of lane identifiers (default: ["A", "B"])
        """
        self.lane_ids = lane_ids or ["A", "B"]
        self.controller = SignalController()
        self.current_phase = 0
        self.phase_start_time = time.time()
        
        # Initialize lane states
        self.lane_states = {
            lane_id: {
                "signal": SignalState.RED,
                "green_time": 15,
                "vehicle_count": 0
            }
            for lane_id in self.lane_ids
        }
        
        # First lane starts green
        self.lane_states[self.lane_ids[0]]["signal"] = SignalState.GREEN
    
    def update(self, lane_counts: Dict[str, int]) -> Dict[str, Dict]:
        """
        Update intersection state based on vehicle counts.
        
        Args:
            lane_counts: Dict mapping lane_id to vehicle count
        
        Returns:
            Current state of all lanes
        """
        # Update vehicle counts and calculate timings
        for lane_id, count in lane_counts.items():
            if lane_id in self.lane_states:
                self.lane_states[lane_id]["vehicle_count"] = count
                timing = self.controller.calculate_green_time(count)
                self.lane_states[lane_id]["green_time"] = timing.green_time
        
        # Check if phase transition needed
        current_lane = self.lane_ids[self.current_phase]
        elapsed = time.time() - self.phase_start_time
        
        if elapsed >= self.lane_states[current_lane]["green_time"]:
            self._transition_phase()
        
        return self.lane_states
    
    def _transition_phase(self):
        """Transition to next signal phase."""
        # Current lane goes yellow then red
        current_lane = self.lane_ids[self.current_phase]
        self.lane_states[current_lane]["signal"] = SignalState.RED
        
        # Next lane goes green
        self.current_phase = (self.current_phase + 1) % len(self.lane_ids)
        next_lane = self.lane_ids[self.current_phase]
        self.lane_states[next_lane]["signal"] = SignalState.GREEN
        
        self.phase_start_time = time.time()
        logger.info(f"🚦 Phase transition: {next_lane} is now GREEN")
    
    def get_display_info(self) -> str:
        """Get formatted display info for all lanes."""
        lines = ["=" * 40, "🚦 INTERSECTION STATUS", "=" * 40]
        
        for lane_id, state in self.lane_states.items():
            signal = state["signal"].value.upper()
            count = state["vehicle_count"]
            green_time = state["green_time"]
            
            emoji = "🟢" if signal == "GREEN" else "🔴" if signal == "RED" else "🟡"
            lines.append(f"{emoji} Lane {lane_id}: {signal} | Vehicles: {count} | Green: {green_time}s")
        
        lines.append("=" * 40)
        return "\n".join(lines)


# Placeholder for future AI integration
class AISignalController:
    """
    Placeholder for AI-powered signal control.
    
    Future implementation will integrate with:
    - Google Vertex AI for traffic prediction
    - Gemini for reasoning and decision support
    """
    
    def __init__(self):
        self.base_controller = SignalController()
        logger.info("🤖 AI Signal Controller initialized (placeholder)")
    
    def predict_optimal_timing(
        self,
        vehicle_count: int,
        time_of_day: str,
        day_of_week: str,
        weather: str = "clear"
    ) -> SignalTiming:
        """
        Predict optimal timing using AI model.
        
        Currently falls back to rule-based logic.
        Will integrate with Vertex AI in future.
        """
        # TODO: Integrate with Vertex AI endpoint
        # For now, use rule-based fallback
        return self.base_controller.calculate_green_time(vehicle_count)
    
    def explain_decision(self, timing: SignalTiming) -> str:
        """
        Generate explanation for timing decision.
        
        Will integrate with Gemini for natural language explanations.
        """
        # TODO: Integrate with Gemini API
        return f"Recommended {timing.green_time}s green time for {timing.vehicle_count} vehicles using {timing.rule_applied} rule."


if __name__ == "__main__":
    # Test the signal controller
    print("🚦 Signal Controller Test Mode")
    
    controller = SignalController()
    
    # Test various vehicle counts
    test_counts = [0, 3, 5, 8, 12, 15, 20]
    
    print("\n📊 Green Time Calculations:")
    print("-" * 50)
    
    for count in test_counts:
        timing = controller.calculate_green_time(count)
        print(f"Vehicles: {count:3d} → Green Time: {timing.green_time}s ({timing.rule_applied})")
    
    # Test intersection simulation
    print("\n🚦 Intersection Simulation:")
    print("-" * 50)
    
    simulator = IntersectionSimulator(["North", "South", "East", "West"])
    
    # Simulate a few updates
    lane_counts = {"North": 12, "South": 5, "East": 18, "West": 3}
    simulator.update(lane_counts)
    print(simulator.get_display_info())
