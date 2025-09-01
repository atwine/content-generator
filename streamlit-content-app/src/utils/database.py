"""
Database management for Streamlit Content A/B Testing Engine
"""

import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from contextlib import contextmanager

from .config import config
from .logger import get_logger

logger = get_logger(__name__)

class DatabaseManager:
    """SQLite database manager for A/B testing experiments"""
    
    def __init__(self, db_path: str = None):
        """
        Initialize database manager
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path or config.DATABASE_PATH
        
        # Ensure database directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database schema
        self.create_tables()
        
        logger.info(f"Database manager initialized with path: {self.db_path}")
    
    @contextmanager
    def get_connection(self):
        """Get database connection with proper error handling"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Enable column access by name
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def create_tables(self):
        """Create database tables if they don't exist"""
        schema_sql = """
        -- Experiments table
        CREATE TABLE IF NOT EXISTS experiments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'draft',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            config JSON
        );

        -- Variations table
        CREATE TABLE IF NOT EXISTS variations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            experiment_id INTEGER,
            name TEXT NOT NULL,
            content JSON,
            model_used TEXT,
            prompt_template TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (experiment_id) REFERENCES experiments (id)
        );

        -- User assignments table
        CREATE TABLE IF NOT EXISTS user_assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            experiment_id INTEGER,
            variation_id INTEGER,
            assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (experiment_id) REFERENCES experiments (id),
            FOREIGN KEY (variation_id) REFERENCES variations (id)
        );

        -- Events table
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            experiment_id INTEGER,
            variation_id INTEGER,
            event_type TEXT,
            event_data JSON,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (experiment_id) REFERENCES experiments (id),
            FOREIGN KEY (variation_id) REFERENCES variations (id)
        );

        -- Create indexes for better performance
        CREATE INDEX IF NOT EXISTS idx_experiments_status ON experiments(status);
        CREATE INDEX IF NOT EXISTS idx_variations_experiment ON variations(experiment_id);
        CREATE INDEX IF NOT EXISTS idx_assignments_session ON user_assignments(session_id);
        CREATE INDEX IF NOT EXISTS idx_assignments_experiment ON user_assignments(experiment_id);
        CREATE INDEX IF NOT EXISTS idx_events_session ON events(session_id);
        CREATE INDEX IF NOT EXISTS idx_events_experiment ON events(experiment_id);
        CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(timestamp);
        """
        
        with self.get_connection() as conn:
            conn.executescript(schema_sql)
            conn.commit()
        
        logger.info("Database tables created successfully")
    
    # Experiment CRUD operations
    def create_experiment(self, name: str, description: str = None, 
                         config_data: Dict[str, Any] = None) -> int:
        """Create a new experiment"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO experiments (name, description, config) 
                   VALUES (?, ?, ?)""",
                (name, description, json.dumps(config_data) if config_data else None)
            )
            experiment_id = cursor.lastrowid
            conn.commit()
        
        logger.info(f"Created experiment: {name} (ID: {experiment_id})")
        return experiment_id
    
    def get_experiment(self, experiment_id: int) -> Optional[Dict[str, Any]]:
        """Get experiment by ID"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM experiments WHERE id = ?", (experiment_id,)
            )
            row = cursor.fetchone()
            
            if row:
                experiment = dict(row)
                if experiment['config']:
                    experiment['config'] = json.loads(experiment['config'])
                return experiment
            return None
    
    def update_experiment(self, experiment_id: int, **kwargs) -> bool:
        """Update experiment fields"""
        if not kwargs:
            return False
        
        # Handle JSON serialization for config
        if 'config' in kwargs and kwargs['config'] is not None:
            kwargs['config'] = json.dumps(kwargs['config'])
        
        # Add updated_at timestamp
        kwargs['updated_at'] = datetime.now().isoformat()
        
        set_clause = ", ".join([f"{key} = ?" for key in kwargs.keys()])
        values = list(kwargs.values()) + [experiment_id]
        
        with self.get_connection() as conn:
            cursor = conn.execute(
                f"UPDATE experiments SET {set_clause} WHERE id = ?", values
            )
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_experiment(self, experiment_id: int) -> bool:
        """Delete experiment and related data"""
        with self.get_connection() as conn:
            # Delete related data first (foreign key constraints)
            conn.execute("DELETE FROM events WHERE experiment_id = ?", (experiment_id,))
            conn.execute("DELETE FROM user_assignments WHERE experiment_id = ?", (experiment_id,))
            conn.execute("DELETE FROM variations WHERE experiment_id = ?", (experiment_id,))
            
            # Delete experiment
            cursor = conn.execute("DELETE FROM experiments WHERE id = ?", (experiment_id,))
            conn.commit()
            
            success = cursor.rowcount > 0
            if success:
                logger.info(f"Deleted experiment ID: {experiment_id}")
            return success
    
    def list_experiments(self, status: str = None) -> List[Dict[str, Any]]:
        """List experiments with optional status filter"""
        query = "SELECT * FROM experiments"
        params = []
        
        if status:
            query += " WHERE status = ?"
            params.append(status)
        
        query += " ORDER BY created_at DESC"
        
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            experiments = []
            
            for row in cursor.fetchall():
                experiment = dict(row)
                if experiment['config']:
                    experiment['config'] = json.loads(experiment['config'])
                experiments.append(experiment)
        
        return experiments
    
    # Variation CRUD operations
    def create_variation(self, experiment_id: int, name: str, content: Dict[str, Any],
                        model_used: str = None, prompt_template: str = None) -> int:
        """Create a new variation"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO variations (experiment_id, name, content, model_used, prompt_template) 
                   VALUES (?, ?, ?, ?, ?)""",
                (experiment_id, name, json.dumps(content), model_used, prompt_template)
            )
            variation_id = cursor.lastrowid
            conn.commit()
        
        logger.info(f"Created variation: {name} for experiment {experiment_id} (ID: {variation_id})")
        return variation_id
    
    def get_variation(self, variation_id: int) -> Optional[Dict[str, Any]]:
        """Get variation by ID"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM variations WHERE id = ?", (variation_id,)
            )
            row = cursor.fetchone()
            
            if row:
                variation = dict(row)
                if variation['content']:
                    variation['content'] = json.loads(variation['content'])
                return variation
            return None
    
    def get_variations_by_experiment(self, experiment_id: int) -> List[Dict[str, Any]]:
        """Get all variations for an experiment"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM variations WHERE experiment_id = ? ORDER BY created_at",
                (experiment_id,)
            )
            variations = []
            
            for row in cursor.fetchall():
                variation = dict(row)
                if variation['content']:
                    variation['content'] = json.loads(variation['content'])
                variations.append(variation)
        
        return variations
    
    def update_variation(self, variation_id: int, **kwargs) -> bool:
        """Update variation fields"""
        if not kwargs:
            return False
        
        # Handle JSON serialization for content
        if 'content' in kwargs and kwargs['content'] is not None:
            kwargs['content'] = json.dumps(kwargs['content'])
        
        set_clause = ", ".join([f"{key} = ?" for key in kwargs.keys()])
        values = list(kwargs.values()) + [variation_id]
        
        with self.get_connection() as conn:
            cursor = conn.execute(
                f"UPDATE variations SET {set_clause} WHERE id = ?", values
            )
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_variation(self, variation_id: int) -> bool:
        """Delete variation and related data"""
        with self.get_connection() as conn:
            # Delete related data first
            conn.execute("DELETE FROM events WHERE variation_id = ?", (variation_id,))
            conn.execute("DELETE FROM user_assignments WHERE variation_id = ?", (variation_id,))
            
            # Delete variation
            cursor = conn.execute("DELETE FROM variations WHERE id = ?", (variation_id,))
            conn.commit()
            
            return cursor.rowcount > 0
    
    # User assignment operations
    def assign_user_to_variation(self, session_id: str, experiment_id: int, 
                               variation_id: int) -> int:
        """Assign user to a variation"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO user_assignments (session_id, experiment_id, variation_id) 
                   VALUES (?, ?, ?)""",
                (session_id, experiment_id, variation_id)
            )
            assignment_id = cursor.lastrowid
            conn.commit()
        
        return assignment_id
    
    def get_user_assignment(self, session_id: str, experiment_id: int) -> Optional[Dict[str, Any]]:
        """Get user's assignment for an experiment"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """SELECT * FROM user_assignments 
                   WHERE session_id = ? AND experiment_id = ?""",
                (session_id, experiment_id)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
    
    # Event tracking operations
    def track_event(self, session_id: str, experiment_id: int, variation_id: int,
                   event_type: str, event_data: Dict[str, Any] = None) -> int:
        """Track an event"""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO events (session_id, experiment_id, variation_id, event_type, event_data) 
                   VALUES (?, ?, ?, ?, ?)""",
                (session_id, experiment_id, variation_id, event_type, 
                 json.dumps(event_data) if event_data else None)
            )
            event_id = cursor.lastrowid
            conn.commit()
        
        return event_id
    
    def get_experiment_events(self, experiment_id: int, 
                            event_type: str = None) -> List[Dict[str, Any]]:
        """Get events for an experiment"""
        query = "SELECT * FROM events WHERE experiment_id = ?"
        params = [experiment_id]
        
        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)
        
        query += " ORDER BY timestamp"
        
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            events = []
            
            for row in cursor.fetchall():
                event = dict(row)
                if event['event_data']:
                    event['event_data'] = json.loads(event['event_data'])
                events.append(event)
        
        return events
    
    def backup_database(self, backup_path: str = None) -> str:
        """Create database backup"""
        if not backup_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"backup_experiments_{timestamp}.db"
        
        with self.get_connection() as source:
            backup_conn = sqlite3.connect(backup_path)
            source.backup(backup_conn)
            backup_conn.close()
        
        logger.info(f"Database backed up to: {backup_path}")
        return backup_path
