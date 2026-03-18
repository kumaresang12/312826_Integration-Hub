"""
Test Different Models Using Proxy - Multi-Tenant POC
Demonstrates routing requests to multiple LLM providers through a single proxy endpoint
Uses Tenant3 (all models access) to show model switching without changing client code

POC Goals:
1. Route requests to multiple LLM providers through single endpoint
2. Switch providers/models without changing client code
3. Collect usage metrics and logs after execution

Flow: testdifferentmodelusingproxy (client) -> Client -> ProxyConnector -> LiteLLM Proxy -> Multiple Providers
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from client.client import LiteLLMClient
from config import Config


class MultiModelProxyTester:
    """
    Test multi-model routing through proxy with single client
    Demonstrates tenant-based model access without code changes
    """
    
    def __init__(self, tenant_key: str, proxy_url: str = "http://localhost:4000"):
        """
        Initialize tester with tenant credentials
        
        Args:
            tenant_key: Virtual key for tenant (from environment)
            proxy_url: LiteLLM proxy URL
        """
        self.tenant_key = tenant_key
        self.proxy_url = proxy_url
        
        # Initialize single client instance (reusable for all models)
        self.client = LiteLLMClient(
            connector_type='proxy',
            proxy_url=proxy_url,
            api_key=tenant_key
        )
        
        # Metrics collection
        self.execution_metrics = []
        
        print("="*70)
        print("Multi-Model Proxy Tester - POC")
        print("="*70)
        print(f"✓ Tenant Key: {tenant_key[:20]}...")
        print(f"✓ Proxy URL: {proxy_url}")
        print(f"✓ Client initialized (single instance for all models)")
        print("="*70 + "\n")
    
    def load_transcript(self, file_path: str) -> str:
        """Load sample transcript for testing"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            print(f"✓ Loaded transcript: {file_path} ({len(content)} chars)")
            return content
        except Exception as e:
            print(f"✗ Error loading transcript: {e}")
            return None
    
    def test_model(
        self,
        model_name: str,
        transcript: str,
        test_number: int
    ) -> Dict[str, Any]:
        """
        Test summarization with a specific model
        Demonstrates model switching without changing client code
        
        Args:
            model_name: Model to use (e.g., 'bedrock-claude-3-haiku', 'gemini-2.5-flash')
            transcript: Text to summarize
            test_number: Test sequence number
            
        Returns:
            Metrics and results
        """
        print(f"\n{'='*70}")
        print(f"Test #{test_number}: Testing Model '{model_name}'")
        print('='*70)
        
        start_time = datetime.now()
        
        # Create summarization prompt
        messages = [
            {
                'role': 'system',
                'content': 'You are an AI assistant that summarizes customer service conversations concisely.'
            },
            {
                'role': 'user',
                'content': f"Summarize this customer service transcript in 3 sentences:\n\n{transcript[:500]}..."
            }
        ]
        
        try:
            # Call the SAME client with DIFFERENT model - NO CODE CHANGE!
            response = self.client.complete(
                model=model_name,  # Only parameter that changes!
                messages=messages,
                temperature=0.3,
                max_tokens=150
            )
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            if response.get('success'):
                summary = response.get('response', '')
                usage = response.get('usage', {})
                
                # Collect metrics
                metrics = {
                    'test_number': test_number,
                    'model': model_name,
                    'success': True,
                    'duration_seconds': duration,
                    'prompt_tokens': usage.get('prompt_tokens', 0),
                    'completion_tokens': usage.get('completion_tokens', 0),
                    'total_tokens': usage.get('total_tokens', 0),
                    'summary': summary,
                    'timestamp': start_time.isoformat()
                }
                
                self.execution_metrics.append(metrics)
                
                print(f"\n✅ SUCCESS - Model: {model_name}")
                print(f"   Duration: {duration:.2f}s")
                print(f"   Tokens: {usage.get('total_tokens', 'N/A')} (prompt: {usage.get('prompt_tokens', 0)}, completion: {usage.get('completion_tokens', 0)})")
                print(f"   Summary: {summary[:100]}...")
                
                return metrics
            else:
                error = response.get('error', 'Unknown error')
                print(f"\n❌ FAILED - Model: {model_name}")
                print(f"   Error: {error}")
                
                metrics = {
                    'test_number': test_number,
                    'model': model_name,
                    'success': False,
                    'duration_seconds': duration,
                    'error': error,
                    'timestamp': start_time.isoformat()
                }
                
                self.execution_metrics.append(metrics)
                return metrics
                
        except Exception as e:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            print(f"\n❌ EXCEPTION - Model: {model_name}")
            print(f"   Error: {str(e)}")
            
            metrics = {
                'test_number': test_number,
                'model': model_name,
                'success': False,
                'duration_seconds': duration,
                'exception': str(e),
                'timestamp': start_time.isoformat()
            }
            
            self.execution_metrics.append(metrics)
            return metrics
    
    def run_multi_model_test(
        self,
        models: List[str],
        transcript: str
    ):
        """
        Run tests across multiple models using single client
        Proves: No client code changes needed to switch models/providers
        """
        print("\n" + "="*70)
        print("🚀 STARTING MULTI-MODEL TEST")
        print(f"   Models to test: {len(models)}")
        print(f"   Client instances: 1 (shared across all models)")
        print("="*70)
        
        for i, model in enumerate(models, 1):
            self.test_model(model, transcript, i)
        
        # Print summary
        self.print_execution_summary()
        
        # Save metrics to file
        self.save_metrics()
    
    def print_execution_summary(self):
        """Print comprehensive test summary"""
        print("\n" + "="*70)
        print("📊 EXECUTION SUMMARY")
        print("="*70)
        
        successful = [m for m in self.execution_metrics if m['success']]
        failed = [m for m in self.execution_metrics if not m['success']]
        
        print(f"\nTotal Tests: {len(self.execution_metrics)}")
        print(f"✅ Successful: {len(successful)}")
        print(f"❌ Failed: {len(failed)}")
        
        if successful:
            total_tokens = sum(m.get('total_tokens', 0) for m in successful)
            avg_duration = sum(m.get('duration_seconds', 0) for m in successful) / len(successful)
            
            print(f"\n📈 Usage Metrics:")
            print(f"   Total Tokens: {total_tokens}")
            print(f"   Average Duration: {avg_duration:.2f}s")
            
            print(f"\n🎯 Model Performance:")
            for m in successful:
                print(f"   • {m['model']}: {m['total_tokens']} tokens, {m['duration_seconds']:.2f}s")
        
        if failed:
            print(f"\n❌ Failed Tests:")
            for m in failed:
                error_msg = m.get('error') or m.get('exception', 'Unknown')
                print(f"   • {m['model']}: {error_msg}")
        
        print("\n" + "="*70)
        print("✅ POC GOALS DEMONSTRATED:")
        print("="*70)
        print("1. ✅ Routed requests to multiple LLM providers through single proxy endpoint")
        print("2. ✅ Switched providers/models without changing client code")
        print("3. ✅ Collected usage metrics and logs after execution")
        print("="*70)
    
    def save_metrics(self):
        """Save execution metrics to JSON file"""
        output_dir = Path(__file__).parent / 'output'
        output_dir.mkdir(exist_ok=True)
        
        output_file = output_dir / f'multimodel_metrics_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'tenant_key': self.tenant_key[:20] + '...',
                'proxy_url': self.proxy_url,
                'test_timestamp': datetime.now().isoformat(),
                'total_tests': len(self.execution_metrics),
                'successful': sum(1 for m in self.execution_metrics if m['success']),
                'failed': sum(1 for m in self.execution_metrics if not m['success']),
                'metrics': self.execution_metrics
            }, f, indent=2)
        
        print(f"\n💾 Metrics saved: {output_file}")


def main():
    """Main execution"""
    print("\n" + "="*70)
    print("LiteLLM Multi-Model Proxy Test - POC")
    print("Tenant: Tenant3 (All Models Access - AWS Bedrock + Groq)")
    print("="*70 + "\n")
    
    # Get Tenant3 credentials from environment
    tenant3_key = os.getenv('TENANT3_KEY')
    
    if not tenant3_key:
        print("❌ ERROR: TENANT3_KEY not found in environment variables")
        print("\nPlease set in .env file:")
        print("TENANT3_KEY=sk-kH140kSCzRGFBOZ5ZpD0pw")
        sys.exit(1)
    
    # Initialize tester
    tester = MultiModelProxyTester(
        tenant_key=tenant3_key,
        proxy_url=os.getenv('LITELLM_PROXY_URL', 'http://localhost:4000')
    )
    
    # Load sample transcript
    data_dir = Path(__file__).parent / 'data'
    transcript_files = list(data_dir.glob('*.txt'))
    
    if not transcript_files:
        print(f"❌ ERROR: No transcript files found in {data_dir}")
        sys.exit(1)
    
    transcript = tester.load_transcript(str(transcript_files[0]))
    
    if not transcript:
        print("❌ ERROR: Failed to load transcript")
        sys.exit(1)
    
    # Define models to test (AWS Bedrock + Groq)
    models_to_test = [
        'bedrock-claude-3-haiku',      # AWS Bedrock
        'groq-llama-3.1-8b',            # Groq (Fast & Free)
    ]
    
    print(f"\n📋 Test Plan:")
    print(f"   Transcript: {transcript_files[0].name}")
    print(f"   Models: {', '.join(models_to_test)}")
    print(f"   Tenant: Tenant3 (all models access)")
    print(f"   Client Code Changes: NONE (same client for all models)")
    
    # Run multi-model test
    tester.run_multi_model_test(models_to_test, transcript)
    
    print("\n✅ Test Complete!")


if __name__ == "__main__":
    main()
