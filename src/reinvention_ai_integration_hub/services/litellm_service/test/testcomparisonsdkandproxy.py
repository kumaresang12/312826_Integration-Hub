"""
Performance Comparison Test: SDK vs Proxy Connector
Runs 5 iterations with the same model using both connectors to evaluate performance
"""

import os
import sys
import time
import json
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
from dotenv import load_dotenv
import statistics

# Load environment variables
load_dotenv()

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from client.client import LiteLLMClient
from config import Config


class PerformanceComparison:
    """Compare SDK vs Proxy connector performance"""
    
    def __init__(self):
        """Initialize the comparison test"""
        self.test_model = os.getenv('TEST_MODEL', 'bedrock/anthropic.claude-3-haiku-20240307-v1:0')
        self.iterations = 5
        self.data_dir = Path(__file__).parent / 'data'
        self.output_dir = Path(__file__).parent / 'output'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        print("\n" + "="*80)
        print("LiteLLM Performance Comparison: SDK vs Proxy")
        print("="*80)
        print(f"Model: {self.test_model}")
        print(f"Iterations: {self.iterations}")
        print(f"Data directory: {self.data_dir}")
    
    def load_sample_transcript(self) -> str:
        """Load a sample transcript for testing"""
        # Look for any transcript file
        transcript_files = list(self.data_dir.glob("*.txt"))
        
        if not transcript_files:
            print(f"\n✗ No transcript files found in {self.data_dir}")
            print("  Please add at least one .txt file to the data directory")
            sys.exit(1)
        
        # Use the first transcript
        transcript_file = transcript_files[0]
        
        with open(transcript_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"\n✓ Loaded transcript: {transcript_file.name}")
        print(f"  Length: {len(content)} characters")
        
        return content
    
    def create_test_messages(self, transcript: str) -> List[Dict[str, str]]:
        """Create standardized test messages"""
        return [
            {
                'role': 'system',
                'content': 'You are an AI assistant specialized in analyzing customer service conversations.'
            },
            {
                'role': 'user',
                'content': f"""Please provide a concise summary of the following transcript.

Include:
1. Main reason for the call
2. Key actions taken
3. Resolution status

Transcript:
{transcript}

Summary:"""
            }
        ]
    
    def run_single_test(
        self,
        client: LiteLLMClient,
        messages: List[Dict[str, str]],
        connector_type: str,
        iteration: int
    ) -> Dict[str, Any]:
        """Run a single summarization test"""
        print(f"\n  [{connector_type.upper()}] Iteration {iteration}/{self.iterations}...", end=' ', flush=True)
        
        start_time = time.time()
        
        try:
            response = client.complete(
                model=self.test_model,
                messages=messages,
                temperature=0.3,
                max_tokens=500
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            if response.get('success'):
                result = {
                    'success': True,
                    'iteration': iteration,
                    'connector_type': connector_type,
                    'duration': duration,
                    'response_length': len(response.get('response', '')),
                    'usage': response.get('usage', {}),
                    'timestamp': datetime.now().isoformat()
                }
                print(f"✓ {duration:.2f}s")
                return result
            else:
                print(f"✗ Failed: {response.get('error')}")
                return {
                    'success': False,
                    'iteration': iteration,
                    'connector_type': connector_type,
                    'error': response.get('error'),
                    'timestamp': datetime.now().isoformat()
                }
        
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            print(f"✗ Exception: {str(e)}")
            return {
                'success': False,
                'iteration': iteration,
                'connector_type': connector_type,
                'duration': duration,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def run_connector_tests(
        self,
        connector_type: str,
        messages: List[Dict[str, str]]
    ) -> List[Dict[str, Any]]:
        """Run all iterations for a connector type"""
        print(f"\n{'-'*80}")
        print(f"Testing {connector_type.upper()} Connector")
        print('-'*80)
        
        # Initialize client
        if connector_type == 'sdk':
            config = Config.get_sdk_config()
        else:
            config = Config.get_proxy_config()
        
        try:
            client = LiteLLMClient(connector_type=connector_type, **config)
            print(f"✓ {connector_type.upper()} client initialized")
        except Exception as e:
            print(f"✗ Failed to initialize {connector_type} client: {e}")
            return []
        
        # Run iterations
        results = []
        for i in range(1, self.iterations + 1):
            result = self.run_single_test(client, messages, connector_type, i)
            results.append(result)
            
            # Small delay between requests
            if i < self.iterations:
                time.sleep(0.5)
        
        return results
    
    def calculate_statistics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate statistics from test results"""
        successful_results = [r for r in results if r.get('success')]
        
        if not successful_results:
            return {
                'success_rate': 0,
                'total_runs': len(results),
                'successful_runs': 0,
                'failed_runs': len(results)
            }
        
        durations = [r['duration'] for r in successful_results]
        
        stats = {
            'success_rate': (len(successful_results) / len(results)) * 100,
            'total_runs': len(results),
            'successful_runs': len(successful_results),
            'failed_runs': len(results) - len(successful_results),
            'duration_stats': {
                'mean': statistics.mean(durations),
                'median': statistics.median(durations),
                'min': min(durations),
                'max': max(durations),
                'stdev': statistics.stdev(durations) if len(durations) > 1 else 0
            }
        }
        
        # Token statistics if available
        token_counts = []
        for r in successful_results:
            usage = r.get('usage', {})
            if usage.get('total_tokens'):
                token_counts.append(usage['total_tokens'])
        
        if token_counts:
            stats['token_stats'] = {
                'mean': statistics.mean(token_counts),
                'median': statistics.median(token_counts),
                'min': min(token_counts),
                'max': max(token_counts)
            }
        
        return stats
    
    def print_comparison_report(
        self,
        sdk_results: List[Dict[str, Any]],
        proxy_results: List[Dict[str, Any]],
        sdk_stats: Dict[str, Any],
        proxy_stats: Dict[str, Any]
    ):
        """Print comparison report"""
        print("\n" + "="*80)
        print("PERFORMANCE COMPARISON REPORT")
        print("="*80)
        
        # SDK Results
        print(f"\n📊 SDK Connector Results:")
        print(f"  Success Rate: {sdk_stats['success_rate']:.1f}% ({sdk_stats['successful_runs']}/{sdk_stats['total_runs']})")
        if sdk_stats.get('duration_stats'):
            dur = sdk_stats['duration_stats']
            print(f"  Average Duration: {dur['mean']:.3f}s")
            print(f"  Median Duration: {dur['median']:.3f}s")
            print(f"  Min/Max: {dur['min']:.3f}s / {dur['max']:.3f}s")
            print(f"  Std Deviation: {dur['stdev']:.3f}s")
        
        if sdk_stats.get('token_stats'):
            tok = sdk_stats['token_stats']
            print(f"  Average Tokens: {tok['mean']:.0f}")
        
        # Proxy Results
        print(f"\n📊 Proxy Connector Results:")
        print(f"  Success Rate: {proxy_stats['success_rate']:.1f}% ({proxy_stats['successful_runs']}/{proxy_stats['total_runs']})")
        if proxy_stats.get('duration_stats'):
            dur = proxy_stats['duration_stats']
            print(f"  Average Duration: {dur['mean']:.3f}s")
            print(f"  Median Duration: {dur['median']:.3f}s")
            print(f"  Min/Max: {dur['min']:.3f}s / {dur['max']:.3f}s")
            print(f"  Std Deviation: {dur['stdev']:.3f}s")
        
        if proxy_stats.get('token_stats'):
            tok = proxy_stats['token_stats']
            print(f"  Average Tokens: {tok['mean']:.0f}")
        
        # Comparison
        print(f"\n🔍 Comparison:")
        
        if sdk_stats.get('duration_stats') and proxy_stats.get('duration_stats'):
            sdk_mean = sdk_stats['duration_stats']['mean']
            proxy_mean = proxy_stats['duration_stats']['mean']
            
            if sdk_mean < proxy_mean:
                diff_pct = ((proxy_mean - sdk_mean) / proxy_mean) * 100
                print(f"  🏆 SDK is faster by {diff_pct:.1f}%")
                print(f"     SDK: {sdk_mean:.3f}s vs Proxy: {proxy_mean:.3f}s")
            else:
                diff_pct = ((sdk_mean - proxy_mean) / sdk_mean) * 100
                print(f"  🏆 Proxy is faster by {diff_pct:.1f}%")
                print(f"     Proxy: {proxy_mean:.3f}s vs SDK: {sdk_mean:.3f}s")
        
        # Reliability comparison
        if sdk_stats['success_rate'] > proxy_stats['success_rate']:
            print(f"  ✓ SDK has higher success rate ({sdk_stats['success_rate']:.1f}% vs {proxy_stats['success_rate']:.1f}%)")
        elif proxy_stats['success_rate'] > sdk_stats['success_rate']:
            print(f"  ✓ Proxy has higher success rate ({proxy_stats['success_rate']:.1f}% vs {sdk_stats['success_rate']:.1f}%)")
        else:
            print(f"  ✓ Both connectors have equal success rate ({sdk_stats['success_rate']:.1f}%)")
        
        print("\n" + "="*80)
    
    def save_results(
        self,
        sdk_results: List[Dict[str, Any]],
        proxy_results: List[Dict[str, Any]],
        sdk_stats: Dict[str, Any],
        proxy_stats: Dict[str, Any]
    ):
        """Save comparison results to JSON file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.output_dir / f"comparison_sdk_proxy_{timestamp}.json"
        
        data = {
            'test_info': {
                'model': self.test_model,
                'iterations': self.iterations,
                'timestamp': datetime.now().isoformat()
            },
            'sdk': {
                'results': sdk_results,
                'statistics': sdk_stats
            },
            'proxy': {
                'results': proxy_results,
                'statistics': proxy_stats
            }
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        print(f"\n💾 Results saved to: {output_file}")
    
    def run_comparison(self):
        """Run the full comparison test"""
        # Load test data
        transcript = self.load_sample_transcript()
        messages = self.create_test_messages(transcript)
        
        # Test SDK connector
        sdk_results = self.run_connector_tests('sdk', messages)
        
        # Small delay between connector types
        print("\n⏳ Waiting 2 seconds before testing proxy connector...")
        time.sleep(2)
        
        # Test Proxy connector
        proxy_results = self.run_connector_tests('proxy', messages)
        
        # Calculate statistics
        sdk_stats = self.calculate_statistics(sdk_results)
        proxy_stats = self.calculate_statistics(proxy_results)
        
        # Print comparison report
        self.print_comparison_report(sdk_results, proxy_results, sdk_stats, proxy_stats)
        
        # Save results
        self.save_results(sdk_results, proxy_results, sdk_stats, proxy_stats)
        
        return {
            'sdk': {'results': sdk_results, 'stats': sdk_stats},
            'proxy': {'results': proxy_results, 'stats': proxy_stats}
        }


def main():
    """Main entry point"""
    try:
        comparison = PerformanceComparison()
        comparison.run_comparison()
        
        print("\n✅ Performance comparison completed successfully!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ Error during comparison: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
