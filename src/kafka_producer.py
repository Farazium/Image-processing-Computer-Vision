"""
Kafka Producer Module

This module handles real-time event publishing to Confluent Kafka.
Publishes traffic data in JSON format for downstream processing.

Supports both local Kafka and Confluent Cloud.
"""

import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
import logging

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import settings

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class TrafficMessage:
    """
    Kafka message schema for traffic data.
    
    This is the standard message format published to the traffic-signals topic.
    
    Attributes:
        timestamp: ISO 8601 formatted timestamp
        lane_id: Identifier for the traffic lane (e.g., "A", "B")
        vehicle_count: Total number of vehicles detected
        recommended_green_time: Calculated green light duration in seconds
        vehicle_breakdown: Optional breakdown by vehicle type
        intersection_id: Optional intersection identifier
    """
    timestamp: str
    lane_id: str
    vehicle_count: int
    recommended_green_time: int
    vehicle_breakdown: Optional[Dict[str, int]] = None
    intersection_id: Optional[str] = None
    
    def to_json(self) -> str:
        """Convert message to JSON string."""
        data = {k: v for k, v in asdict(self).items() if v is not None}
        return json.dumps(data)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {k: v for k, v in asdict(self).items() if v is not None}


class KafkaTrafficProducer:
    """
    Confluent Kafka producer for traffic signal data.
    
    Handles connection management and message publishing to Kafka.
    Supports both local Kafka and Confluent Cloud with authentication.
    
    Example:
        producer = KafkaTrafficProducer()
        producer.publish_traffic_data("A", 15, 30, {"car": 10, "bus": 5})
    """
    
    def __init__(self, config=None):
        """
        Initialize Kafka producer.
        
        Args:
            config: KafkaConfig instance (uses global settings if None)
        """
        self.config = config or settings.kafka
        self.producer = None
        self._connected = False
        
        if self.config.enabled:
            self._connect()
        else:
            logger.info("📡 Kafka is disabled. Messages will be logged locally.")
    
    def _connect(self):
        """
        Establish connection to Kafka cluster.
        
        Configures the producer based on whether we're connecting to
        local Kafka or Confluent Cloud.
        """
        try:
            from confluent_kafka import Producer
            
            # Base configuration
            conf = {
                'bootstrap.servers': self.config.bootstrap_servers,
                'acks': self.config.acks,
                'retries': self.config.retries,
            }
            
            # Add Confluent Cloud authentication if credentials provided
            if self.config.api_key and self.config.api_secret:
                conf.update({
                    'security.protocol': 'SASL_SSL',
                    'sasl.mechanisms': 'PLAIN',
                    'sasl.username': self.config.api_key,
                    'sasl.password': self.config.api_secret,
                })
                logger.info("🔐 Using Confluent Cloud authentication")
            
            self.producer = Producer(conf)
            self._connected = True
            logger.info(f"✅ Connected to Kafka: {self.config.bootstrap_servers}")
            logger.info(f"📤 Publishing to topic: {self.config.topic}")
            
        except ImportError:
            logger.warning("⚠️ confluent-kafka not installed. Run: pip install confluent-kafka")
            self._connected = False
        except Exception as e:
            logger.error(f"❌ Failed to connect to Kafka: {e}")
            self._connected = False
    
    def _delivery_callback(self, err, msg):
        """
        Callback for message delivery reports.
        
        Args:
            err: Error if delivery failed, None on success
            msg: Message that was delivered
        """
        if err is not None:
            logger.error(f"❌ Message delivery failed: {err}")
        else:
            logger.debug(f"✅ Message delivered to {msg.topic()} [{msg.partition()}]")
    
    def publish_traffic_data(
        self,
        lane_id: str,
        vehicle_count: int,
        recommended_green_time: int,
        vehicle_breakdown: Optional[Dict[str, int]] = None,
        intersection_id: Optional[str] = None
    ) -> TrafficMessage:
        """
        Publish traffic data to Kafka.
        
        Creates a TrafficMessage and publishes it to the configured topic.
        If Kafka is disabled, logs the message locally instead.
        
        Args:
            lane_id: Lane identifier (e.g., "A", "B", "North", "South")
            vehicle_count: Total number of vehicles detected
            recommended_green_time: Calculated green light duration
            vehicle_breakdown: Optional dict of vehicle counts by type
            intersection_id: Optional intersection identifier
        
        Returns:
            TrafficMessage that was published/logged
        """
        # Create message with current timestamp
        message = TrafficMessage(
            timestamp=datetime.now(timezone.utc).isoformat(),
            lane_id=lane_id,
            vehicle_count=vehicle_count,
            recommended_green_time=recommended_green_time,
            vehicle_breakdown=vehicle_breakdown,
            intersection_id=intersection_id
        )
        
        # Publish or log
        if self._connected and self.producer:
            self._publish_message(message)
        else:
            self._log_message(message)
        
        return message
    
    def _publish_message(self, message: TrafficMessage):
        """
        Publish message to Kafka topic.
        
        Args:
            message: TrafficMessage to publish
        """
        try:
            self.producer.produce(
                topic=self.config.topic,
                key=message.lane_id,
                value=message.to_json(),
                callback=self._delivery_callback
            )
            # Trigger delivery callbacks
            self.producer.poll(0)
            
        except Exception as e:
            logger.error(f"❌ Failed to publish message: {e}")
            self._log_message(message)  # Fallback to logging
    
    def _log_message(self, message: TrafficMessage):
        """
        Log message locally when Kafka is disabled or unavailable.
        
        Args:
            message: TrafficMessage to log
        """
        logger.info(f"📝 Traffic Data: {message.to_json()}")
    
    def flush(self, timeout: float = 5.0):
        """
        Wait for all messages to be delivered.
        
        Call this before shutting down to ensure all messages are sent.
        
        Args:
            timeout: Maximum time to wait in seconds
        """
        if self.producer:
            remaining = self.producer.flush(timeout)
            if remaining > 0:
                logger.warning(f"⚠️ {remaining} messages not delivered")
    
    def close(self):
        """Close the producer connection."""
        self.flush()
        logger.info("🔌 Kafka producer closed")


class MockKafkaProducer:
    """
    Mock Kafka producer for testing without Kafka.
    
    Stores messages in memory instead of sending to Kafka.
    Useful for local development and testing.
    """
    
    def __init__(self):
        self.messages = []
        logger.info("🧪 Using mock Kafka producer (messages stored in memory)")
    
    def publish_traffic_data(
        self,
        lane_id: str,
        vehicle_count: int,
        recommended_green_time: int,
        vehicle_breakdown: Optional[Dict[str, int]] = None,
        intersection_id: Optional[str] = None
    ) -> TrafficMessage:
        """Store message in memory instead of publishing."""
        message = TrafficMessage(
            timestamp=datetime.now(timezone.utc).isoformat(),
            lane_id=lane_id,
            vehicle_count=vehicle_count,
            recommended_green_time=recommended_green_time,
            vehicle_breakdown=vehicle_breakdown,
            intersection_id=intersection_id
        )
        self.messages.append(message)
        logger.info(f"📝 Stored: {message.to_json()}")
        return message
    
    def get_messages(self):
        """Get all stored messages."""
        return self.messages
    
    def clear(self):
        """Clear stored messages."""
        self.messages = []
    
    def flush(self, timeout: float = 5.0):
        """No-op for mock producer."""
        pass
    
    def close(self):
        """No-op for mock producer."""
        pass


def create_producer(use_mock: bool = False) -> KafkaTrafficProducer:
    """
    Factory function to create appropriate producer.
    
    Args:
        use_mock: Force use of mock producer
    
    Returns:
        KafkaTrafficProducer or MockKafkaProducer instance
    """
    if use_mock:
        return MockKafkaProducer()
    return KafkaTrafficProducer()


if __name__ == "__main__":
    # Test the producer
    print("📡 Kafka Producer Test Mode")
    
    # Use mock producer for testing
    producer = MockKafkaProducer()
    
    # Publish test messages
    for i in range(5):
        msg = producer.publish_traffic_data(
            lane_id="A",
            vehicle_count=10 + i,
            recommended_green_time=30,
            vehicle_breakdown={"car": 8, "bus": 2 + i}
        )
        print(f"Published: {msg.to_json()}")
    
    producer.close()
    print("✅ Test complete!")
