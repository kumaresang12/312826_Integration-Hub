"""
Test Summarizer for LiteLLM
Reads transcript data and uses the client to generate summaries
Flow: testsummarizer -> client (SDK/Proxy mode) -> connectors
"""

import os
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
import json
import argparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add parent directory to path to import modules
sys.path.append(str(Path(__file__).parent.parent))

from client.client import LiteLLMClient, ConnectorType
from config import Config
from utils import setup_logging, format_messages, extract_text_from_response


class TranscriptSummarizer:
    """
    Summarizer for agent-customer transcripts
    Uses LiteLLM client to generate intelligent summaries
    """
    
    def __init__(
        self,
        connector_type: str = 'sdk',
        model: str = 'gpt-3.5-turbo',
        **connector_config
    ):
        """
        Initialize the summarizer
        
        Args:
            connector_type: 'sdk' or 'proxy'
            model: Model to use for summarization
            **connector_config: Configuration for the connector
        """
        self.model = model
        self.client = LiteLLMClient(
            connector_type=connector_type,
            **connector_config
        )
        
        print(f"✓ Summarizer initialized with {connector_type} connector")
        print(f"  Model: {model}")
    
    def load_transcript(self, file_path: str) -> str:
        """
        Load transcript from file
        
        Args:
            file_path: Path to transcript file
            
        Returns:
            Transcript content as string
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            print(f"✓ Loaded transcript: {file_path}")
            print(f"  Length: {len(content)} characters")
            return content
        except Exception as e:
            print(f"✗ Error loading transcript: {e}")
            return None
    
    def load_all_transcripts(self, data_dir: str) -> Dict[str, str]:
        """
        Load all transcript files from a directory
        
        Args:
            data_dir: Directory containing transcript files
            
        Returns:
            Dictionary mapping filename to content
        """
        data_path = Path(data_dir)
        transcripts = {}
        
        if not data_path.exists():
            print(f"✗ Data directory not found: {data_dir}")
            return transcripts
        
        # Load all .txt files
        for file_path in data_path.glob("*.txt"):
            content = self.load_transcript(str(file_path))
            if content:
                transcripts[file_path.name] = content
        
        print(f"\n✓ Loaded {len(transcripts)} transcript(s)")
        return transcripts
    
    def create_summary_prompt(self, transcript: str, summary_type: str = 'standard') -> List[Dict[str, str]]:
        """
        Create prompt for summarization
        
        Args:
            transcript: The transcript text
            summary_type: Type of summary ('standard', 'detailed', 'bullet')
            
        Returns:
            Messages list for the LLM
        """
        prompts = {
            'standard': """
You are an expert at analyzing customer service conversations. Please provide a concise summary of the following transcript between an agent and a customer.

Include:
1. Main reason for the call
2. Key actions taken
3. Resolution status
4. Any important details

Transcript:
{transcript}

Summary:
""",
            'detailed': """
You are an expert at analyzing customer service conversations. Please provide a detailed analysis of the following transcript.

Include:
1. Call Purpose: What the customer needed
2. Agent Actions: Steps taken by the agent
3. Customer Information: Key details mentioned
4. Resolution: How the issue was resolved
5. Response Time Analysis: Comment on agent responsiveness
6. Quality Assessment: Overall call quality

Transcript:
{transcript}

Detailed Analysis:
""",
            'bullet': """
You are an expert at analyzing customer service conversations. Please summarize the following transcript in concise bullet points.

Format:
• Call Purpose: [brief description]
• Key Actions: [list of actions]
• Resolution: [outcome]
• Notable Details: [any important points]

Transcript:
{transcript}

Bullet Point Summary:
"""
        }
        
        system_prompt = "You are an AI assistant specialized in analyzing and summarizing customer service conversations."
        user_prompt = prompts.get(summary_type, prompts['standard']).format(transcript=transcript)
        
        return [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt}
        ]
    
    def summarize(
        self,
        transcript: str,
        summary_type: str = 'standard',
        temperature: float = 0.3,
        max_tokens: int = 500
    ) -> Dict[str, Any]:
        """
        Generate summary for a transcript
        
        Args:
            transcript: The transcript text
            summary_type: Type of summary ('standard', 'detailed', 'bullet')
            temperature: LLM temperature (lower = more focused)
            max_tokens: Maximum tokens for summary
            
        Returns:
            Dictionary containing summary and metadata
        """
        print(f"\n{'='*70}")
        print(f"Generating {summary_type} summary...")
        print('='*70)
        
        # Create prompt
        messages = self.create_summary_prompt(transcript, summary_type)
        
        # Call client (which routes to SDK or Proxy connector)
        response = self.client.complete(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        
        if response.get('success'):
            summary = response.get('response', '')
            usage = response.get('usage', {})
            
            result = {
                'success': True,
                'summary': summary,
                'model': self.model,
                'summary_type': summary_type,
                'usage': usage,
                'transcript_length': len(transcript)
            }
            
            print(f"\n✓ Summary generated successfully")
            print(f"  Tokens used: {usage.get('total_tokens', 'N/A')}")
            
            return result
        else:
            print(f"\n✗ Failed to generate summary: {response.get('error')}")
            return {
                'success': False,
                'error': response.get('error'),
                'model': self.model
            }
    
    def summarize_stream(
        self,
        transcript: str,
        summary_type: str = 'standard',
        temperature: float = 0.3,
        max_tokens: int = 500
    ):
        """
        Generate summary with streaming output
        
        Args:
            transcript: The transcript text
            summary_type: Type of summary
            temperature: LLM temperature
            max_tokens: Maximum tokens for summary
            
        Yields:
            Summary chunks as they are generated
        """
        print(f"\n{'='*70}")
        print(f"Generating {summary_type} summary (streaming)...")
        print('='*70 + "\n")
        
        messages = self.create_summary_prompt(transcript, summary_type)
        
        full_summary = ""
        for chunk in self.client.stream_complete(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        ):
            if chunk.get('success'):
                text = chunk.get('chunk', '')
                full_summary += text
                yield text
            else:
                print(f"\n✗ Error in streaming: {chunk.get('error')}")
                break
        
        print(f"\n\n✓ Streaming complete")
        print(f"  Total length: {len(full_summary)} characters")
    
    def summarize_batch(
        self,
        transcripts: Dict[str, str],
        summary_type: str = 'standard',
        output_dir: Optional[str] = None
    ) -> Dict[str, Dict[str, Any]]:
        """
        Summarize multiple transcripts
        
        Args:
            transcripts: Dictionary of filename -> transcript content
            summary_type: Type of summary
            output_dir: Optional directory to save summaries
            
        Returns:
            Dictionary mapping filename to summary result
        """
        print(f"\n{'='*70}")
        print(f"Batch Summarization: {len(transcripts)} transcript(s)")
        print('='*70)
        
        results = {}
        
        for i, (filename, transcript) in enumerate(transcripts.items(), 1):
            print(f"\n[{i}/{len(transcripts)}] Processing: {filename}")
            print("-" * 70)
            
            result = self.summarize(transcript, summary_type)
            results[filename] = result
            
            # Save to file if output directory specified
            if output_dir and result.get('success'):
                self._save_summary(filename, result, output_dir)
        
        return results
    
    def _save_summary(self, filename: str, result: Dict[str, Any], output_dir: str):
        """Save summary to file"""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Create output filename
        base_name = Path(filename).stem
        output_file = output_path / f"{base_name}_summary.txt"
        
        # Save summary
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(f"Summary for: {filename}\n")
            f.write(f"Model: {result.get('model')}\n")
            f.write(f"Type: {result.get('summary_type')}\n")
            f.write(f"Tokens: {result.get('usage', {}).get('total_tokens', 'N/A')}\n")
            f.write("="*70 + "\n\n")
            f.write(result.get('summary', ''))
        
        print(f"  ✓ Summary saved: {output_file}")


def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(
        description="LiteLLM Transcript Summarizer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Summarize with SDK connector
  python test/testsummarizer.py --mode sdk --model gpt-3.5-turbo
  
  # Summarize with Proxy connector
  python test/testsummarizer.py --mode proxy --url http://localhost:4000
  
  # Generate detailed summary
  python test/testsummarizer.py --type detailed --model gpt-4
  
  # Save summaries to file
  python test/testsummarizer.py --output test/output
  
  # Use streaming mode
  python test/testsummarizer.py --stream
        """
    )
    
    # Connector options
    parser.add_argument(
        '--mode',
        type=str,
        choices=['sdk', 'proxy'],
        default='sdk',
        help="Connector mode: 'sdk' or 'proxy' (default: sdk)"
    )
    parser.add_argument(
        '--url',
        type=str,
        default='http://localhost:4000',
        help="Proxy URL (for proxy mode)"
    )
    
    # Model options
    parser.add_argument(
        '--model',
        type=str,
        default='gpt-3.5-turbo',
        help="Model to use for summarization"
    )
    
    # Summary options
    parser.add_argument(
        '--type',
        type=str,
        choices=['standard', 'detailed', 'bullet'],
        default='standard',
        help="Summary type"
    )
    parser.add_argument(
        '--temperature',
        type=float,
        default=0.3,
        help="Temperature for generation (0.0-1.0)"
    )
    parser.add_argument(
        '--stream',
        action='store_true',
        help="Use streaming mode"
    )
    
    # Data options
    parser.add_argument(
        '--data-dir',
        type=str,
        default=str(Path(__file__).parent / 'data'),
        help="Directory containing transcript files"
    )
    parser.add_argument(
        '--file',
        type=str,
        help="Specific file to summarize (instead of all files)"
    )
    parser.add_argument(
        '--output',
        type=str,
        help="Output directory for summaries"
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging('INFO')
    
    print("\n" + "="*70)
    print("LiteLLM Transcript Summarizer")
    print("="*70)
    print(f"Mode: {args.mode.upper()}")
    print(f"Model: {args.model}")
    print(f"Summary Type: {args.type}")
    
    # Initialize connector config
    if args.mode == 'sdk':
        connector_config = Config.get_sdk_config()
    else:
        connector_config = Config.get_proxy_config()
        # Override URL if provided via command line
        if args.url:
            connector_config['proxy_url'] = args.url
    
    # Initialize summarizer
    try:
        summarizer = TranscriptSummarizer(
            connector_type=args.mode,
            model=args.model,
            **connector_config
        )
    except Exception as e:
        print(f"\n✗ Failed to initialize summarizer: {e}")
        sys.exit(1)
    
    # Load transcripts
    if args.file:
        # Single file
        transcript = summarizer.load_transcript(args.file)
        if not transcript:
            sys.exit(1)
        
        # Generate summary
        if args.stream:
            print("\nSummary:\n" + "-"*70)
            for chunk in summarizer.summarize_stream(
                transcript,
                summary_type=args.type,
                temperature=args.temperature
            ):
                print(chunk, end='', flush=True)
            print()
        else:
            result = summarizer.summarize(
                transcript,
                summary_type=args.type,
                temperature=args.temperature
            )
            
            if result.get('success'):
                print("\nSummary:\n" + "-"*70)
                print(result['summary'])
                print("-"*70)
    else:
        # Multiple files
        transcripts = summarizer.load_all_transcripts(args.data_dir)
        
        if not transcripts:
            print("\n✗ No transcripts found")
            sys.exit(1)
        
        # Batch summarization
        results = summarizer.summarize_batch(
            transcripts,
            summary_type=args.type,
            output_dir=args.output
        )
        
        # Print results
        print("\n" + "="*70)
        print("Batch Summary Results")
        print("="*70)
        
        successful = sum(1 for r in results.values() if r.get('success'))
        print(f"\n✓ Successfully summarized: {successful}/{len(results)}")
        
        for filename, result in results.items():
            if result.get('success'):
                print(f"\n{filename}:")
                print("-" * 70)
                print(result['summary'][:200] + "..." if len(result['summary']) > 200 else result['summary'])


if __name__ == "__main__":
    main()
