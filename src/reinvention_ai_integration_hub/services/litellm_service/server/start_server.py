"""
LiteLLM Proxy Server Startup Script
Platform-agnostic startup for LiteLLM proxy server
Automatically loads configuration from .env file
"""

import os
import sys
import subprocess
from pathlib import Path


def print_error(message):
    """Print error message with formatting"""
    print(f"\n✗ ERROR: {message}\n")


def check_and_install_dependencies():
    """Check and install required dependencies"""
    required_packages = {
        'litellm': 'litellm[proxy]',
        'dotenv': 'python-dotenv',
        'backoff': 'backoff',
        'fastapi': 'fastapi',
        'uvicorn': 'uvicorn'
    }
    
    missing_packages = []
    
    for package, install_name in required_packages.items():
        try:
            if package == 'dotenv':
                __import__('dotenv')
            else:
                __import__(package)
        except ImportError:
            missing_packages.append(install_name)
    
    # Install missing packages
    if missing_packages:
        print(f"Installing missing dependencies: {', '.join(missing_packages)}")
        for install_name in missing_packages:
            try:
                subprocess.run(
                    [sys.executable, "-m", "pip", "install", install_name],
                    check=True,
                    capture_output=False
                )
                print(f"  ✓ Installed {install_name}")
            except subprocess.CalledProcessError as e:
                print(f"  ✗ Failed to install {install_name}: {e}")
                return False
    
    # Verify litellm installation
    try:
        import litellm
        # Try to get version, but don't fail if not available
        try:
            version = litellm.__version__
            print(f"✓ LiteLLM version {version} ready")
        except AttributeError:
            print("✓ LiteLLM installed and ready")
        return True
    except ImportError:
        print("✗ Failed to verify LiteLLM installation")
        return False


def load_environment():
    """Load environment variables from .env file"""
    from dotenv import load_dotenv
    
    # Get project root directory
    project_root = Path(__file__).parent.parent
    env_file = project_root / ".env"
    
    if env_file.exists():
        print(f"✓ Loading environment from: {env_file}")
        load_dotenv(env_file, override=True)
        return True
    else:
        print(f"⚠ Warning: .env file not found at {env_file}")
        print("  Server will start but API keys may not be available")
        print(f"  Create .env file from .env.example template")
        return False


def start_server(config_path: str = None, host: str = None, port: int = None, debug: bool = False, database: bool = False):
    """
    Start the LiteLLM proxy server
    
    Args:
        config_path: Path to config.yaml file (default: server/config.yaml)
        host: Host to bind to (default: 0.0.0.0 or from .env)
        port: Port to bind to (default: 4000 or from .env)
        debug: Enable debug mode
        database: Enable database and admin UI
    """
    print("\n" + "="*70)
    print("LiteLLM Proxy Server - Platform Agnostic Startup")
    print("="*70 + "\n")
    
    # Step 1: Check and install dependencies
    print("[1/4] Checking dependencies...")
    if not check_and_install_dependencies():
        print_error("Failed to install required dependencies")
        print("\nTry manually installing:")
        print("  pip install 'litellm[proxy]' backoff fastapi uvicorn python-dotenv pyyaml")
        sys.exit(1)
    
    # Verify litellm CLI is available
    try:
        # Test if litellm command is available
        result = subprocess.run(
            ["litellm", "--help"],
            capture_output=True,
            timeout=5
        )
        if result.returncode != 0:
            print_error("LiteLLM CLI not found. Installing...")
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--upgrade", "litellm[proxy]"],
                check=True
            )
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        print("  Note: Testing litellm command availability...")
    except Exception as e:
        print(f"  Warning: Could not verify litellm CLI: {e}")
    
    # Step 2: Load environment variables
    print("\n[2/4] Loading environment configuration...")
    load_environment()
    
    # Explicitly ensure UI credentials are set (required for Admin UI)
    if not os.getenv('UI_USERNAME'):
        os.environ['UI_USERNAME'] = 'admin'
        print("  ⚠ UI_USERNAME not in .env, using default: admin")
    if not os.getenv('UI_PASSWORD'):
        os.environ['UI_PASSWORD'] = 'admin123'
        print("  ⚠ UI_PASSWORD not in .env, using default: admin123")
    
    print(f"  ✓ UI Username: {os.getenv('UI_USERNAME')}")
    print(f"  ✓ UI Password: {'*' * len(os.getenv('UI_PASSWORD', ''))}")
    
    # Step 3: Determine configuration
    print("\n[3/4] Preparing server configuration...")
    
    # Config file path
    if config_path is None:
        config_path = Path(__file__).parent / "config.yaml"
    else:
        config_path = Path(config_path)
    
    if not config_path.exists():
        print(f"✗ Config file not found: {config_path}")
        sys.exit(1)
    
    print(f"✓ Config file: {config_path}")
    
    # Host and port from env or defaults
    host = host or os.getenv('LITELLM_HOST', '0.0.0.0')
    port = port or int(os.getenv('LITELLM_PORT', '4000'))
    
    print(f"✓ Server address: http://{host}:{port}")
    
    # Step 4: Start the server using LiteLLM CLI (proper way)
    print("\n[4/4] Starting LiteLLM Proxy Server...")
    print("="*70)
    
    try:
        # Get master key for display
        master_key = os.getenv('LITELLM_MASTER_KEY', 'sk-1234')
        print(f"✓ Master Key configured: {master_key}")
        print(f"✓ Use this key for both API calls and Admin UI login")
        print(f"✓ Config file: {config_path} ({config_path.stat().st_size} bytes)")
        
        # Server configuration
        if database:
            database_url = os.getenv('DATABASE_URL', '')
            if database_url:
                print(f"✓ Database enabled: {database_url.split('@')[0]}@...")
                print(f"✓ Admin UI will be available at: http://{host}:{port}/ui")
            else:
                print("⚠️  Warning: DATABASE_URL not found in .env")
        
        print("\n📡 Server Information:")
        print(f"   Health Check:      http://{host}:{port}/health")
        print(f"   Chat Completions:  http://{host}:{port}/chat/completions")
        print(f"   Models List:       http://{host}:{port}/models")
        print(f"   API Documentation: http://{host}:{port}/")
        if database:
            print(f"   Admin UI:          http://{host}:{port}/ui")
            print(f"\n🔐 Admin UI Login:")
            print(f"   Username: {os.getenv('UI_USERNAME', 'admin')}")
            print(f"   Password: {os.getenv('UI_PASSWORD', 'admin123')}")
        print(f"\n🔑 API Authentication:")
        print(f"   Master Key: {master_key}")
        print("\n💡 Tip: Press Ctrl+C to stop the server")
        print("="*70 + "\n")
        
        # Build litellm command
        cmd = [
            "litellm",
            "--config", str(config_path),
            "--host", host,
            "--port", str(port),
            "--detailed_debug" if debug else "--debug"
        ]
        
        # Run the litellm command
        subprocess.run(cmd, check=True)
        
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped gracefully")
    except Exception as e:
        print(f"\n✗ Error starting server: {e}")
        print("\n🔧 Troubleshooting:")
        print("1. Ensure litellm is installed: pip install 'litellm[proxy]'")
        print("2. Ensure uvicorn is installed: pip install uvicorn")
        print(f"3. Python executable: {sys.executable}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="LiteLLM Proxy Server - Platform Agnostic Startup",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python start_server.py
  python start_server.py --port 8000
  python start_server.py --debug
  python start_server.py --database
  python start_server.py --config custom_config.yaml --host 127.0.0.1

Environment Variables (optional):
  LITELLM_HOST - Server host (default: 0.0.0.0)
  LITELLM_PORT - Server port (default: 4000)
  DATABASE_URL - Database connection (for --database flag)
  
All API keys should be set in .env file.
        """
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to config.yaml file (default: server/config.yaml)"
    )
    parser.add_argument(
        "--host",
        type=str,
        help="Host to bind to (default: 0.0.0.0 or LITELLM_HOST env var)"
    )
    parser.add_argument(
        "--port",
        type=int,
        help="Port to bind to (default: 4000 or LITELLM_PORT env var)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode with verbose logging"
    )
    parser.add_argument(
        "--database",
        action="store_true",
        help="Enable database and admin UI (requires DATABASE_URL in .env)"
    )
    
    args = parser.parse_args()
    
    start_server(
        config_path=args.config,
        host=args.host,
        port=args.port,
        debug=args.debug,
        database=args.database
    )


if __name__ == "__main__":
    main()
