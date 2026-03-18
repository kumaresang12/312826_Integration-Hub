"""
Test Throttling/Rate Limiting - LiteLLM Proxy POC
==================================================

This test demonstrates rate limiting enforcement at the tenant level.

Test Scenario:
- Tenant2: AWS Bedrock models only, Rate Limit: 2 requests per minute
- Make 3 requests in quick succession
- Expected: First 2 succeed, 3rd request gets 429 (Rate Limit Exceeded)

Key Features Demonstrated:
1. Rate limiting per tenant/virtual key
2. 429 error handling
3. Rate limit enforcement by LiteLLM proxy
4. Request timing and throttling metrics
"""

import os
import sys
import json
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from client.client import LiteLLMClient

# Load environment variables
load_dotenv()

# Configuration
TENANT2_KEY = os.getenv('TENANT2_KEY')  # Tenant with 2 RPM limit
PROXY_URL = os.getenv('LITELLM_PROXY_URL', 'http://localhost:4000')
OUTPUT_DIR = Path(__file__).parent / 'output'

# Test configuration
TEST_MODEL = 'bedrock-claude-3-haiku'  # Tenant2 has access to Bedrock models
RATE_LIMIT = 2  # Requests per minute
TEST_REQUESTS = 3  # Number of requests to make (exceeds limit)

def print_header(title):
    """Print formatted section header"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")

def print_test_info(request_num, total):
    """Print test request information"""
    print(f"\n{'─'*80}")
    print(f"  REQUEST {request_num}/{total}")
    print(f"{'─'*80}")

def make_test_request(client, model, request_num):
    """
    Make a test request and capture metrics
    
    Args:
        client: LiteLLMClient instance
        model: Model name to use
        request_num: Request number for tracking
        
    Returns:
        dict: Request metrics including success status, error info, timing
    """
    start_time = time.time()
    timestamp = datetime.now().isoformat()
    
    messages = [
        {
            'role': 'user',
            'content': f'Say "Request {request_num} successful" in 5 words or less.'
        }
    ]
    
    metrics = {
        'request_number': request_num,
        'timestamp': timestamp,
        'model': model,
        'success': False,
        'status_code': None,
        'error': None,
        'response': None,
        'duration_seconds': 0,
        'tokens': {}
    }
    
    try:
        print(f"🚀 Sending request {request_num} to {model}...")
        
        response = client.complete(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=50
        )
        
        duration = time.time() - start_time
        metrics['duration_seconds'] = round(duration, 3)
        
        # Check if response indicates failure (ProxyConnector returns dict with success=False on error)
        if not response.get('success', True):
            error_str = response.get('error', 'Unknown error')
            metrics['error'] = error_str
            metrics['success'] = False
            
            # Check if it's a 429 error
            if '429' in error_str or 'rate limit' in error_str.lower() or 'too many requests' in error_str.lower():
                metrics['status_code'] = 429
                print(f"⚠️  RATE LIMIT EXCEEDED - Status: 429")
                print(f"   Error: {error_str}")
                print(f"   Duration: {duration:.3f}s")
                print(f"   ✅ Rate limiting is working as expected!")
            else:
                # Other error
                metrics['status_code'] = 500
                print(f"❌ ERROR - Status: 500")
                print(f"   Error: {error_str}")
                print(f"   Duration: {duration:.3f}s")
        else:
            # Success case
            metrics['success'] = True
            metrics['status_code'] = 200
            metrics['response'] = response.get('response', '')
            
            if 'usage' in response:
                metrics['tokens'] = response['usage']
            
            print(f"✅ SUCCESS - Status: 200")
            print(f"   Response: {response.get('response', '')[:100]}")
            print(f"   Duration: {duration:.3f}s")
            if 'usage' in response:
                print(f"   Tokens: {response['usage']}")
        
    except Exception as e:
        duration = time.time() - start_time
        error_str = str(e)
        
        metrics['duration_seconds'] = round(duration, 3)
        metrics['error'] = error_str
        metrics['success'] = False  # Explicitly set to False on exception
        
        # Check if it's a 429 error
        if '429' in error_str or 'rate limit' in error_str.lower() or 'too many requests' in error_str.lower():
            metrics['status_code'] = 429
            print(f"⚠️  RATE LIMIT EXCEEDED - Status: 429")
            print(f"   Error: {error_str}")
            print(f"   Duration: {duration:.3f}s")
            print(f"   ✅ Rate limiting is working as expected!")
        else:
            # Other error
            metrics['status_code'] = 500
            print(f"❌ ERROR - Status: 500")
            print(f"   Error: {error_str}")
            print(f"   Duration: {duration:.3f}s")
    
    return metrics

def run_throttling_test():
    """
    Main test function for rate limiting
    """
    print_header("RATE LIMITING TEST - TENANT2")
    
    print(f"📋 Test Configuration:")
    print(f"   Tenant: Tenant2 (AWS Bedrock only)")
    print(f"   Rate Limit: {RATE_LIMIT} requests per minute")
    print(f"   Test Requests: {TEST_REQUESTS} (exceeds limit)")
    print(f"   Model: {TEST_MODEL}")
    print(f"   Proxy URL: {PROXY_URL}")
    print(f"   Virtual Key: {TENANT2_KEY[:20]}...")
    
    if not TENANT2_KEY:
        print("\n❌ ERROR: TENANT2_KEY not found in .env file")
        print("   Please add TENANT2_KEY to your .env file")
        return
    
    # Initialize client
    print("\n🔧 Initializing LiteLLM Client (Proxy Mode)...")
    client = LiteLLMClient(
        connector_type='proxy',
        proxy_url=PROXY_URL,
        api_key=TENANT2_KEY
    )
    print("✅ Client initialized")
    
    # Test metrics storage
    all_metrics = []
    test_start_time = time.time()
    
    # Make requests in quick succession
    print_header(f"MAKING {TEST_REQUESTS} REQUESTS (Rate Limit: {RATE_LIMIT} RPM)")
    
    for i in range(1, TEST_REQUESTS + 1):
        print_test_info(i, TEST_REQUESTS)
        
        # Make request
        metrics = make_test_request(client, TEST_MODEL, i)
        all_metrics.append(metrics)
        
        # Small delay between requests (but within same minute)
        if i < TEST_REQUESTS:
            delay = 0.5  # 500ms delay
            print(f"\n⏳ Waiting {delay}s before next request...")
            time.sleep(delay)
    
    test_duration = time.time() - test_start_time
    
    # Analyze results
    print_header("TEST RESULTS ANALYSIS")
    
    successful_requests = sum(1 for m in all_metrics if m['success'])
    rate_limited_requests = sum(1 for m in all_metrics if m['status_code'] == 429)
    error_requests = sum(1 for m in all_metrics if m['status_code'] == 500)
    
    print(f"📊 Summary:")
    print(f"   Total Requests: {TEST_REQUESTS}")
    print(f"   Successful (200): {successful_requests}")
    print(f"   Rate Limited (429): {rate_limited_requests}")
    print(f"   Errors (500): {error_requests}")
    print(f"   Total Duration: {test_duration:.3f}s")
    
    print(f"\n📈 Request Timeline:")
    for i, metrics in enumerate(all_metrics, 1):
        status = "✅ SUCCESS" if metrics['success'] else f"⚠️  {metrics['status_code']}"
        print(f"   Request {i}: {status} - {metrics['duration_seconds']:.3f}s - {metrics['timestamp']}")
    
    # Validation
    print(f"\n🔍 Validation:")
    expected_success = min(RATE_LIMIT, TEST_REQUESTS)
    expected_rate_limited = max(0, TEST_REQUESTS - RATE_LIMIT)
    
    validation_passed = (
        successful_requests == expected_success and
        rate_limited_requests == expected_rate_limited
    )
    
    if validation_passed:
        print(f"   ✅ PASS: Rate limiting working correctly!")
        print(f"      - Expected {expected_success} successful requests, got {successful_requests}")
        print(f"      - Expected {expected_rate_limited} rate-limited requests, got {rate_limited_requests}")
    else:
        print(f"   ⚠️  UNEXPECTED: Results differ from expected")
        print(f"      - Expected {expected_success} successful, got {successful_requests}")
        print(f"      - Expected {expected_rate_limited} rate-limited, got {rate_limited_requests}")
    
    # Save detailed metrics
    OUTPUT_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = OUTPUT_DIR / f'throttling_test_{timestamp}.json'
    
    output_data = {
        'test_name': 'Rate Limiting Test - Tenant2',
        'test_timestamp': datetime.now().isoformat(),
        'configuration': {
            'tenant': 'Tenant2',
            'model': TEST_MODEL,
            'rate_limit_rpm': RATE_LIMIT,
            'total_requests': TEST_REQUESTS,
            'proxy_url': PROXY_URL
        },
        'results': {
            'total_requests': TEST_REQUESTS,
            'successful_requests': successful_requests,
            'rate_limited_requests': rate_limited_requests,
            'error_requests': error_requests,
            'test_duration_seconds': round(test_duration, 3),
            'validation_passed': validation_passed
        },
        'request_metrics': all_metrics
    }
    
    with open(output_file, 'w') as f:
        json.dump(output_data, f, indent=2)
    
    print(f"\n💾 Detailed metrics saved to: {output_file.name}")
    
    # Final summary
    print_header("TEST COMPLETE")
    
    if validation_passed:
        print("✅ Rate limiting test PASSED")
        print(f"   - Tenant2 can make {RATE_LIMIT} requests per minute")
        print(f"   - Additional requests are blocked with 429 error")
        print("   - Rate limiting is enforced correctly by LiteLLM proxy")
    else:
        print("⚠️  Rate limiting test results were unexpected")
        print("   - Check the detailed metrics file for more information")
        print("   - Verify rate limit configuration in Admin UI")
    
    print(f"\n📁 Output: test/output/{output_file.name}")
    print("="*80 + "\n")

def main():
    """Main entry point"""
    try:
        run_throttling_test()
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
