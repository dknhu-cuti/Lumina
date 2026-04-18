"""
Memory Repository — Interface + Mock Implementation.

Uses the Repository Pattern so the data layer can be swapped
from an in-memory mock to an asyncpg PostgreSQL implementation
without changing the MemoryAgent logic.
"""

import uuid
from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from agents.models import (
    ContextQueryResult,
    MemorySummary,
    ProfileUpdate,
    TherapySessionLog,
)


# ──────────────────────────────────────────────
# Profile field checklist — which fields we track
# ──────────────────────────────────────────────

PROFILE_TRACKED_FIELDS = [
    "preferred_pronoun",
    "self_description",
    "hobbies",
    "education_status",
    "occupation",
    "dislikes",
    "favorite_color",
    "family_situation",
]


# ──────────────────────────────────────────────
# Interface (Abstract Base)
# ──────────────────────────────────────────────

class IMemoryRepository(ABC):
    """Contract that any data-layer implementation must satisfy."""

    # ── Rule 1: Profile Update ──
    @abstractmethod
    async def update_profile(self, player_id: str, updates: Dict[str, Any]) -> bool:
        """Update specific fields in PLAYER_PROFILES for the given player."""
        ...

    # ── Rule 2: General Context Query ──
    @abstractmethod
    async def query_context(self, player_id: str) -> ContextQueryResult:
        """Return missing profile fields, recent topics, and evidence summaries."""
        ...

    # ── Rule 3: Counter-Evidence Query (CBT) ──
    @abstractmethod
    async def query_counter_evidence(self, player_id: str, key_word: str) -> List[str]:
        """Search DAILY_MEMORIES for positive memories that contradict the key_word."""
        ...

    # ── Rule 4: Log Therapy Session ──
    @abstractmethod
    async def log_therapy_session(self, log: TherapySessionLog) -> str:
        """Insert a therapy session record. Returns the generated therapy_session_id."""
        ...

    # ── Rule 5: Comfort Topics Query (Crisis) ──
    @abstractmethod
    async def query_comfort_topics(self, player_id: str) -> List[str]:
        """Find topics with consistently very high positive Plutchik scores.
        Returns empty list if no topics meet the criteria."""
        ...

    # ── Helpers ──
    @abstractmethod
    async def add_daily_memory(self, player_id: str, memory: MemorySummary) -> str:
        """Store a daily memory record. Returns the generated memory_id."""
        ...

    @abstractmethod
    async def get_profile(self, player_id: str) -> Optional[Dict[str, Any]]:
        """Get full player profile. Returns None if player not found."""
        ...


# ──────────────────────────────────────────────
# Mock Implementation (In-Memory)
# ──────────────────────────────────────────────

# Thresholds for positive emotion detection
POSITIVE_EMOTIONS = {"joy", "trust", "anticipation", "surprise"}
HIGH_POSITIVE_THRESHOLD = 0.6   # for counter_evidence (Rule 3)
COMFORT_THRESHOLD = 0.7         # for comfort_topics (Rule 5), intentionally stricter


class MockMemoryRepository(IMemoryRepository):
    """In-memory implementation using Python dicts/lists.
    
    Data mirrors the relational schema:
      - _profiles:          { player_id: { field: value, ... } }
      - _daily_memories:    { player_id: [ MemorySummary, ... ] }
      - _therapy_sessions:  [ TherapySessionLog, ... ]
    """

    def __init__(self):
        self._profiles: Dict[str, Dict[str, Any]] = {}
        self._daily_memories: Dict[str, List[MemorySummary]] = {}
        self._therapy_sessions: List[Dict[str, Any]] = []

    # ── Seed helpers (for testing) ──

    def seed_profile(self, player_id: str, data: Dict[str, Any]) -> None:
        """Pre-populate a player profile for testing."""
        self._profiles[player_id] = data

    def seed_memory(self, player_id: str, memory: MemorySummary) -> None:
        """Pre-populate a daily memory for testing."""
        if player_id not in self._daily_memories:
            self._daily_memories[player_id] = []
        self._daily_memories[player_id].append(memory)

    # ── Rule 1: Profile Update ──

    async def update_profile(self, player_id: str, updates: Dict[str, Any]) -> bool:
        if player_id not in self._profiles:
            # Auto-create profile if it doesn't exist yet
            self._profiles[player_id] = {field: None for field in PROFILE_TRACKED_FIELDS}

        for key, value in updates.items():
            self._profiles[player_id][key] = value
        return True

    # ── Rule 2: General Context Query ──

    async def query_context(self, player_id: str) -> ContextQueryResult:
        # 1. Missing profile fields
        profile = self._profiles.get(player_id, {})
        missing_fields = [
            field for field in PROFILE_TRACKED_FIELDS
            if field not in profile
            or profile[field] is None
            or profile[field] == ""
            or profile[field] == []
        ]

        # 2-3. Recent memories → topics + evidence
        memories = self._daily_memories.get(player_id, [])
        # Take the 5 most recent (they are appended chronologically)
        recent = memories[-5:] if memories else []

        recent_topics: List[str] = []
        evidence: List[str] = []
        for mem in recent:
            recent_topics.extend(mem.topics)
            evidence.append(mem.summary_text)

        # Deduplicate topics while preserving order
        seen = set()
        unique_topics = []
        for topic in recent_topics:
            if topic not in seen:
                seen.add(topic)
                unique_topics.append(topic)

        return ContextQueryResult(
            missing_fields=missing_fields,
            recent_topics=unique_topics,
            evidence=evidence,
        )

    # ── Rule 3: Counter-Evidence Query (CBT) ──

    async def query_counter_evidence(self, player_id: str, key_word: str) -> List[str]:
        memories = self._daily_memories.get(player_id, [])
        results: List[str] = []
        key_lower = key_word.lower()

        for mem in memories:
            # Check if any positive emotion score is high
            has_high_positive = any(
                mem.emotion_snapshot.get(emo, 0.0) >= HIGH_POSITIVE_THRESHOLD
                for emo in POSITIVE_EMOTIONS
            )
            if not has_high_positive:
                continue

            # Check if the summary or topics relate to the keyword
            text_blob = (mem.summary_text + " " + " ".join(mem.topics)).lower()
            if key_lower in text_blob:
                results.append(mem.summary_text)

        return results

    # ── Rule 4: Log Therapy Session ──

    async def log_therapy_session(self, log: TherapySessionLog) -> str:
        session_id = str(uuid.uuid4())
        record = log.model_dump()
        record["therapy_session_id"] = session_id
        record["started_at"] = datetime.now().isoformat()
        self._therapy_sessions.append(record)
        return session_id

    # ── Rule 5: Comfort Topics Query (Crisis) ──

    async def query_comfort_topics(self, player_id: str) -> List[str]:
        memories = self._daily_memories.get(player_id, [])
        if not memories:
            return []

        # Count how many times each topic appears with very high positive scores
        topic_positive_count: Dict[str, int] = {}
        topic_total_count: Dict[str, int] = {}

        for mem in memories:
            max_positive = max(
                (mem.emotion_snapshot.get(emo, 0.0) for emo in POSITIVE_EMOTIONS),
                default=0.0,
            )
            is_very_positive = max_positive >= COMFORT_THRESHOLD

            for topic in mem.topics:
                topic_total_count[topic] = topic_total_count.get(topic, 0) + 1
                if is_very_positive:
                    topic_positive_count[topic] = topic_positive_count.get(topic, 0) + 1

        # CRITICAL: Only return topics where the MAJORITY of occurrences are very positive
        # and the topic appears at least once with high positivity
        comfort_topics = [
            topic
            for topic, pos_count in topic_positive_count.items()
            if pos_count >= 1 and pos_count / topic_total_count[topic] >= 0.5
        ]

        return comfort_topics if comfort_topics else []

    # ── Helpers ──

    async def add_daily_memory(self, player_id: str, memory: MemorySummary) -> str:
        memory_id = str(uuid.uuid4())
        if player_id not in self._daily_memories:
            self._daily_memories[player_id] = []
        self._daily_memories[player_id].append(memory)
        return memory_id

    async def get_profile(self, player_id: str) -> Optional[Dict[str, Any]]:
        return self._profiles.get(player_id)


# ──────────────────────────────────────────────────────────────────────────────
# PostgreSQL Implementation (Supabase)
# ──────────────────────────────────────────────────────────────────────────────

class PostgreSQLMemoryRepository(IMemoryRepository):
    """Production PostgreSQL/Supabase implementation of IMemoryRepository.
    
    Uses asyncpg-based repository functions from db/ module:
    - db.memory_repo: daily_memories, emotion_analyses, therapy_sessions
    - db.player_repo: player profiles, psychological_profile JSONB
    - db.session_repo: session state snapshots (FSM tracking)
    """
    
    def __init__(self):
        """Initialize with imports of db repositories."""
        from db import memory_repo, player_repo, session_repo
        self.memory_repo = memory_repo
        self.player_repo = player_repo
        self.session_repo = session_repo
    
    # ── Rule 1: Profile Update ──
    async def update_profile(self, player_id: str, updates: Dict[str, Any]) -> bool:
        """Update player profile fields.
        
        Maps update keys to correct storage location:
        - Direct fields (nickname, age, preferred_pronoun, healing_goal, bonding_level) 
          → update_player_field()
        - 8-field psychological profile (pronoun, description, hobbies, education, 
          occupation, dislikes, color, family) → update_psychological_profile_field()
        """
        try:
            for key, value in updates.items():
                # Direct player table fields
                if key in self.player_repo.ALLOWED_PROFILE_FIELDS:
                    await self.player_repo.update_player_field(player_id, key, value)
                # Psychological profile JSONB fields
                elif key in self.player_repo.PSYCHOLOGICAL_PROFILE_FIELDS:
                    # Map key aliases if needed
                    field_map = {
                        "preferred_pronoun": "pronoun",
                        "self_description": "description",
                        "favorite_color": "color",
                        "family_situation": "family",
                        "education_status": "education"
                    }
                    field = field_map.get(key, key)
                    await self.player_repo.update_psychological_profile_field(player_id, field, value)
            return True
        except Exception as e:
            print(f"Error updating profile: {e}")
            return False
    
    # ── Rule 2: General Context Query ──
    async def query_context(self, player_id: str) -> ContextQueryResult:
        """Query profile gaps, recent topics, and evidence.
        
        Returns:
        - missing_fields: profile fields not yet filled
        - recent_topics: topics from last 5 daily memories
        - evidence: summaries from recent daily memories
        """
        try:
            # Get player profile
            profile = await self.player_repo.get_player_psychological_profile(player_id)
            
            # Find missing fields (None or empty)
            missing_fields = [
                field for field in PROFILE_TRACKED_FIELDS
                if profile.get(field) is None or profile.get(field) == ""
            ]
            
            # Get recent daily memories
            daily_mems = await self.memory_repo.get_daily_memories(player_id, limit=5)
            
            recent_topics: List[str] = []
            evidence: List[str] = []
            
            for mem in daily_mems:
                topics = mem.get("topics", [])
                if isinstance(topics, str):
                    topics = [topics]  # Handle string case
                recent_topics.extend(topics)
                
                summary = mem.get("summary_text", "")
                if summary:
                    evidence.append(summary)
            
            # Deduplicate topics
            seen = set()
            unique_topics = []
            for topic in recent_topics:
                if topic not in seen:
                    seen.add(topic)
                    unique_topics.append(topic)
            
            return ContextQueryResult(
                missing_fields=missing_fields,
                recent_topics=unique_topics,
                evidence=evidence
            )
        except Exception as e:
            print(f"Error querying context: {e}")
            return ContextQueryResult(missing_fields=[], recent_topics=[], evidence=[])
    
    # ── Rule 3: Counter-Evidence Query (CBT) ──
    async def query_counter_evidence(self, player_id: str, key_word: str) -> List[str]:
        """Find positive memories that counter a negative belief.
        
        Returns summaries of memories with high positive emotion scores
        that relate to the keyword.
        """
        try:
            daily_mems = await self.memory_repo.get_daily_memories(player_id, limit=30)
            results: List[str] = []
            key_lower = key_word.lower()
            
            for mem in daily_mems:
                emotion_snap = mem.get("emotion_snapshot", {})
                
                # Check if any positive emotion is high
                has_high_positive = any(
                    emotion_snap.get(emo, 0.0) >= HIGH_POSITIVE_THRESHOLD
                    for emo in POSITIVE_EMOTIONS
                )
                if not has_high_positive:
                    continue
                
                # Check if summary or topics relate to keyword
                summary = mem.get("summary_text", "").lower()
                topics = mem.get("topics", [])
                topics_text = " ".join(topics).lower()
                text_blob = summary + " " + topics_text
                
                if key_lower in text_blob:
                    results.append(mem.get("summary_text", ""))
            
            return results
        except Exception as e:
            print(f"Error querying counter-evidence: {e}")
            return []
    
    # ── Rule 4: Log Therapy Session ──
    async def log_therapy_session(self, log: TherapySessionLog) -> str:
        """Log a therapy session outcome to emotion_analyses and optionally therapy_sessions.
        
        Args:
            log: TherapySessionLog with session details
            
        Returns:
            analysis_id of the logged emotion analysis
        """
        try:
            # Extract data from TherapySessionLog
            player_id = log.player_id
            session_id = log.session_id
            
            # Write emotion analysis with Plutchik scores
            analysis_id = await self.memory_repo.write_emotion_analysis(
                player_id=player_id,
                session_id=session_id,
                joy=log.emotion.get("joy", 0.0) if hasattr(log, "emotion") else 0.0,
                trust=log.emotion.get("trust", 0.0) if hasattr(log, "emotion") else 0.0,
                fear=log.emotion.get("fear", 0.0) if hasattr(log, "emotion") else 0.0,
                surprise=log.emotion.get("surprise", 0.0) if hasattr(log, "emotion") else 0.0,
                sadness=log.emotion.get("sadness", 0.0) if hasattr(log, "emotion") else 0.0,
                disgust=log.emotion.get("disgust", 0.0) if hasattr(log, "emotion") else 0.0,
                anger=log.emotion.get("anger", 0.0) if hasattr(log, "emotion") else 0.0,
                anticipation=log.emotion.get("anticipation", 0.0) if hasattr(log, "emotion") else 0.0,
                dominant_emotion=getattr(log, "dominant_emotion", "neutral"),
                intensity=getattr(log, "intensity", 0.5),
                is_red_flag=getattr(log, "is_crisis", False),
                cognitive_distortion=getattr(log, "cognitive_distortion", None),
                context_topic=getattr(log, "topic", None)
            )
            
            # Optionally log to daily_memories if summary available
            if hasattr(log, "summary") and log.summary:
                from datetime import date
                await self.memory_repo.write_daily_summary(
                    player_id=player_id,
                    session_date=str(date.today()),
                    summary_text=log.summary,
                    topics=getattr(log, "topics", []),
                    emotion_snapshot=getattr(log, "emotion", {})
                )
            
            return analysis_id
        except Exception as e:
            print(f"Error logging therapy session: {e}")
            return ""
    
    # ── Rule 5: Comfort Topics Query (Crisis) ──
    async def query_comfort_topics(self, player_id: str) -> List[str]:
        """Find comfort topics: topics with consistently high positive emotions.
        
        Returns topics that appear with high positive scores in majority of occurrences.
        """
        try:
            daily_mems = await self.memory_repo.get_daily_memories(player_id, limit=50)
            
            if not daily_mems:
                return []
            
            topic_positive_count: Dict[str, int] = {}
            topic_total_count: Dict[str, int] = {}
            
            for mem in daily_mems:
                emotion_snap = mem.get("emotion_snapshot", {})
                max_positive = max(
                    (emotion_snap.get(emo, 0.0) for emo in POSITIVE_EMOTIONS),
                    default=0.0
                )
                is_very_positive = max_positive >= COMFORT_THRESHOLD
                
                topics = mem.get("topics", [])
                for topic in topics:
                    topic_total_count[topic] = topic_total_count.get(topic, 0) + 1
                    if is_very_positive:
                        topic_positive_count[topic] = topic_positive_count.get(topic, 0) + 1
            
            # Return topics where majority occurrences are very positive
            comfort_topics = [
                topic
                for topic, pos_count in topic_positive_count.items()
                if pos_count >= 1 and pos_count / topic_total_count.get(topic, 1) >= 0.5
            ]
            
            return comfort_topics if comfort_topics else []
        except Exception as e:
            print(f"Error querying comfort topics: {e}")
            return []
    
    # ── Helpers ──
    async def add_daily_memory(self, player_id: str, memory: MemorySummary) -> str:
        """Add a daily memory record to database."""
        try:
            from datetime import date
            memory_id = await self.memory_repo.write_daily_summary(
                player_id=player_id,
                session_date=str(date.today()),
                summary_text=memory.summary_text,
                topics=memory.topics,
                emotion_snapshot=memory.emotion_snapshot
            )
            return memory_id
        except Exception as e:
            print(f"Error adding daily memory: {e}")
            return ""
    
    async def get_profile(self, player_id: str) -> Optional[Dict[str, Any]]:
        """Get full player profile including psychological fields."""
        try:
            player = await self.player_repo.get_player_by_id(player_id)
            if not player:
                return None
            
            # Extract psychological profile if present
            psych_profile = player.get("psychological_profile", {})
            
            # Return merged profile
            return {
                **{k: v for k, v in player.items() if k != "psychological_profile"},
                **psych_profile
            }
        except Exception as e:
            print(f"Error getting profile: {e}")
            return None
