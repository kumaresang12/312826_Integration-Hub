#!/usr/bin/env python3
"""
Populate marketplace_info field for all agents in agent_registry table.

This script reads marketplace metadata from example_marketplace_agents.json
and updates the marketplace_info JSONB field for existing agents in the
agent_registry table. It does NOT modify any other agent fields.

USAGE:
    Basic usage (updates database):
        python populate_marketplace_info.py config/example_marketplace_agents.json
    
    With verbose output:
        python populate_marketplace_info.py config/example_marketplace_agents.json -v
    
    Dry run (shows what would be updated without making changes):
        python populate_marketplace_info.py config/example_marketplace_agents.json --dry-run
    
    Generate summary report:
        python populate_marketplace_info.py config/example_marketplace_agents.json --report

REQUIREMENTS:
    - example_marketplace_agents.json file
    - DATABASE_URL environment variable set (in .env)
    - psycopg2 installed
    - Agents already exist in agent_registry table

EXAMPLE:
    python src/reinvention_ai_integration_hub/helpers/populate_marketplace_info.py \\
        config/example_marketplace_agents.json --report
"""

import json
import os
import sys
import argparse
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import psycopg2
from psycopg2.extras import Json
from dotenv import load_dotenv

# Load .env file from project root
project_root = Path(__file__).resolve().parent.parent.parent.parent
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)


class MarketplaceInfoPopulator:
    """Populate marketplace_info for existing agents from marketplace data."""
    
    def __init__(self, database_url: str, verbose: bool = False):
        """
        Initialize the populator.
        
        Args:
            database_url: PostgreSQL connection string
            verbose: Enable verbose output
        """
        self.database_url = database_url
        self.verbose = verbose
        self.updated_count = 0
        self.skipped_count = 0
        self.not_found_count = 0
        self.errors = []
        self.updates = {}  # Track what was updated
    
    def load_marketplace_data(self, marketplace_file: str) -> List[Dict[str, Any]]:
        """
        Load marketplace agents from JSON file.
        
        Args:
            marketplace_file: Path to example_marketplace_agents.json
            
        Returns:
            List of marketplace agent dictionaries
        """
        marketplace_path = Path(marketplace_file)
        if not marketplace_path.exists():
            raise FileNotFoundError(f"Marketplace file not found: {marketplace_file}")
        
        with open(marketplace_path, 'r') as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            raise ValueError(f"Expected marketplace file to contain a list, got {type(data)}")
        
        if self.verbose:
            print(f"✓ Loaded {len(data)} marketplace agents from {marketplace_file}")
        
        return data
    
    def match_agent_id(self, marketplace_agent: Dict[str, Any]) -> Optional[str]:
        """
        Extract agent_name from marketplace agent data.
        
        Args:
            marketplace_agent: Marketplace agent dictionary
            
        Returns:
            agent_name or None
        """
        agent_name = marketplace_agent.get("stepName", "").strip()
        if not agent_name:
            return None
        
        return agent_name
    
    def extract_marketplace_info(self, marketplace_agent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract marketplace info from marketplace agent data.
        
        Args:
            marketplace_agent: Full marketplace agent dictionary
            
        Returns:
            marketplace_info dictionary suitable for JSONB storage
        """
        # Build marketplace info from the agent data
        marketplace_info = {
            "assetType": marketplace_agent.get("assetType", "Agent"),
            "version": marketplace_agent.get("version", "1.0.0"),
            "description": marketplace_agent.get("description", ""),
            "publisher": marketplace_agent.get("publisher", ""),
            "license": marketplace_agent.get("license", ""),
            "lastUpdated": marketplace_agent.get("lastUpdated", ""),
            "domain": marketplace_agent.get("domain", []),
            "department": marketplace_agent.get("department", ""),
            "capabilities": marketplace_agent.get("capabilities", []),
            "integration": marketplace_agent.get("integration", []),
            "usecases": marketplace_agent.get("usecases", []),
            "roiAndValue": marketplace_agent.get("roiAndValue", {}),
            "validations": marketplace_agent.get("validations", {}),
            "catalogPolicies": marketplace_agent.get("catalogPolicies", {}),
            "monitoring": marketplace_agent.get("monitoring", {}),
            "deployment": marketplace_agent.get("deployment", {}),
            "permissions": marketplace_agent.get("permissions", {}),
            "packaging": marketplace_agent.get("packaging", {}),
            "environment": marketplace_agent.get("environment", {}),
            "observability": marketplace_agent.get("observability", {}),
            "input_output": marketplace_agent.get("input_output", {}),
            "runtime": marketplace_agent.get("runtime", {}),
            "dependencies": marketplace_agent.get("dependencies", {}),
        }
        
        return marketplace_info
    
    def find_agent_in_db(self, agent_name: str, conn) -> Optional[Tuple[str, str]]:
        """
        Find an agent in the database by agent_name.
        
        Args:
            agent_name: Agent name to match (e.g., "Business Analyst")
            conn: Database connection
            
        Returns:
            Tuple of (agent_id, agent_name) or None if not found
        """
        cursor = conn.cursor()
        
        try:
            # Try exact match first (case-insensitive)
            cursor.execute(
                "SELECT agent_id, agent_name FROM agent_registry WHERE LOWER(agent_name) = LOWER(%s)",
                (agent_name,)
            )
            result = cursor.fetchone()
            if result:
                return result
            
            return None
        finally:
            cursor.close()
    
    def update_agent_marketplace_info(
        self, 
        agent_id: str, 
        marketplace_info: Dict[str, Any],
        conn,
        dry_run: bool = False
    ) -> bool:
        """
        Update marketplace_info for a single agent.
        
        Args:
            agent_id: Agent ID in database
            marketplace_info: Marketplace info to set
            conn: Database connection
            dry_run: If True, don't actually update
            
        Returns:
            True if updated, False otherwise
        """
        cursor = conn.cursor()
        
        try:
            if dry_run:
                # Just show what would be updated
                if self.verbose:
                    print(f"  [DRY RUN] Would update {agent_id} marketplace_info ({len(json.dumps(marketplace_info))} bytes)")
                self.updates[agent_id] = "would update"
                return True
            
            # Update the agent
            cursor.execute(
                """
                UPDATE agent_registry 
                SET marketplace_info = %s,
                    updated_at = NOW()
                WHERE agent_id = %s
                RETURNING agent_id
                """,
                (Json(marketplace_info), agent_id)
            )
            
            result = cursor.fetchone()
            if result:
                conn.commit()
                self.updates[agent_id] = "updated"
                if self.verbose:
                    print(f"  ✓ Updated {agent_id}")
                return True
            else:
                conn.rollback()
                return False
                
        except Exception as e:
            conn.rollback()
            self.errors.append(f"Error updating {agent_id}: {str(e)}")
            if self.verbose:
                print(f"  ✗ Error updating {agent_id}: {str(e)}")
            return False
        finally:
            cursor.close()
    
    def ensure_marketplace_info_column(self, conn) -> bool:
        """
        Ensure marketplace_info column exists in agent_registry table.
        Creates it if it doesn't exist.
        
        Args:
            conn: Database connection
            
        Returns:
            True if column exists or was created, False otherwise
        """
        cursor = conn.cursor()
        
        try:
            # Check if column exists
            cursor.execute("""
                SELECT EXISTS (
                    SELECT 1 
                    FROM information_schema.columns 
                    WHERE table_name = 'agent_registry' 
                    AND column_name = 'marketplace_info'
                )
            """)
            
            column_exists = cursor.fetchone()[0]
            
            if column_exists:
                if self.verbose:
                    print("✓ marketplace_info column already exists")
                return True
            
            # Create column if it doesn't exist
            if self.verbose:
                print("→ Creating marketplace_info column...")
            
            cursor.execute("""
                ALTER TABLE agent_registry 
                ADD COLUMN marketplace_info JSONB DEFAULT NULL
            """)
            
            conn.commit()
            
            if self.verbose:
                print("✓ marketplace_info column created successfully")
            
            return True
            
        except Exception as e:
            conn.rollback()
            self.errors.append(f"Error ensuring marketplace_info column: {str(e)}")
            if self.verbose:
                print(f"✗ Error creating marketplace_info column: {str(e)}")
            return False
        finally:
            cursor.close()
    
    def populate(
        self, 
        marketplace_file: str, 
        dry_run: bool = False
    ) -> Tuple[int, int, int, List[str]]:
        """
        Populate marketplace_info for all agents.
        
        Args:
            marketplace_file: Path to example_marketplace_agents.json
            dry_run: If True, don't actually update the database
            
        Returns:
            Tuple of (updated_count, skipped_count, not_found_count, errors)
        """
        # Load marketplace data
        marketplace_agents = self.load_marketplace_data(marketplace_file)
        
        # Connect to database
        try:
            conn = psycopg2.connect(self.database_url)
        except Exception as e:
            raise ConnectionError(f"Failed to connect to database: {str(e)}")
        
        # Ensure marketplace_info column exists
        if not self.ensure_marketplace_info_column(conn):
            if self.errors and "Error ensuring marketplace_info column" in str(self.errors[-1]):
                raise Exception("Failed to ensure marketplace_info column exists")
        
        if self.verbose:
            print(f"\n{'='*60}")
            print(f"POPULATING MARKETPLACE_INFO")
            print(f"{'='*60}")
            if dry_run:
                print("DRY RUN MODE - No database changes will be made\n")
            else:
                print("LIVE MODE - Database will be updated\n")
        
        try:
            for idx, marketplace_agent in enumerate(marketplace_agents, 1):
                step_name = marketplace_agent.get("stepName", "Unknown")
                
                if self.verbose:
                    print(f"\n[{idx}/{len(marketplace_agents)}] Processing: {step_name}")
                
                # Extract marketplace info
                marketplace_info = self.extract_marketplace_info(marketplace_agent)
                
                # Find matching agent in database by agent_name
                agent_name = self.match_agent_id(marketplace_agent)
                if not agent_name:
                    if self.verbose:
                        print(f"  ⚠ Skipped: No stepName found")
                    self.skipped_count += 1
                    continue
                
                agent_match = self.find_agent_in_db(agent_name, conn)
                if not agent_match:
                    if self.verbose:
                        print(f"  ✗ Not found in database: {agent_name}")
                    self.not_found_count += 1
                    continue
                
                agent_id, matched_agent_name = agent_match
                
                # Update marketplace info
                if self.update_agent_marketplace_info(agent_id, marketplace_info, conn, dry_run):
                    self.updated_count += 1
                else:
                    self.errors.append(f"Failed to update {agent_id}")
        
        finally:
            conn.close()
        
        return self.updated_count, self.skipped_count, self.not_found_count, self.errors
    
    def get_summary(self) -> str:
        """Get summary report of the population operation."""
        summary = f"""
{'='*60}
MARKETPLACE_INFO POPULATION SUMMARY
{'='*60}
Updated:     {self.updated_count} agents
Skipped:     {self.skipped_count} agents (no stepName)
Not found:   {self.not_found_count} agents (not in database)
Errors:      {len(self.errors)} errors

"""
        if self.errors:
            summary += "ERRORS:\n"
            for error in self.errors:
                summary += f"  • {error}\n"
            summary += "\n"
        
        if self.updates:
            summary += "UPDATES:\n"
            for agent_id, status in self.updates.items():
                summary += f"  • {agent_id}: {status}\n"
            summary += "\n"
        
        return summary


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Populate marketplace_info field for agents in agent_registry table"
    )
    
    parser.add_argument(
        "marketplace_file",
        help="Path to example_marketplace_agents.json file (required)"
    )
    
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be updated without making changes"
    )
    
    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate summary report"
    )
    
    args = parser.parse_args()
    
    # Get database URL from environment
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        print("❌ Error: DATABASE_URL environment variable not set")
        print("   Set it in .env file or export it: export DATABASE_URL='postgresql://...'")
        return 1
    
    # Validate marketplace file
    marketplace_path = Path(args.marketplace_file)
    if not marketplace_path.exists():
        print(f"❌ Error: Marketplace file not found: {args.marketplace_file}")
        return 1
    
    try:
        # Create populator
        populator = MarketplaceInfoPopulator(
            database_url=database_url,
            verbose=args.verbose or args.report
        )
        
        # Populate marketplace info
        updated, skipped, not_found, errors = populator.populate(
            marketplace_file=args.marketplace_file,
            dry_run=args.dry_run
        )
        
        # Show report
        if args.report or args.verbose:
            print(populator.get_summary())
        
        # Show success message
        if errors:
            print(f"⚠️  Completed with {len(errors)} error(s)")
            return 1
        else:
            if args.dry_run:
                print(f"✅ Dry run complete - would update {updated} agents")
            else:
                print(f"✅ Successfully populated marketplace_info for {updated} agents")
            return 0
    
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        return 1
    except ConnectionError as e:
        print(f"❌ Error: {e}")
        return 1
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
