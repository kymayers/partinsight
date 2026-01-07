"""
Reddit Scraper for NYC Nightclub Data
This module provides functionality to scrape Reddit for information about nightclubs in New York City.
"""

import praw
import pandas as pd
from datetime import datetime
import os
from typing import List, Dict, Optional
import json
import time


class RedditNightclubScraper:
    """Scraper for collecting nightclub data from Reddit."""

    def __init__(self, client_id: str = None, client_secret: str = None,
                 user_agent: str = None):
        """
        Initialize the Reddit scraper.

        Args:
            client_id: Reddit API client ID
            client_secret: Reddit API client secret
            user_agent: User agent string for Reddit API
        """
        # Load credentials from environment variables if not provided
        self.client_id = client_id or os.getenv('REDDIT_CLIENT_ID')
        self.client_secret = client_secret or os.getenv('REDDIT_CLIENT_SECRET')
        self.user_agent = user_agent or os.getenv('REDDIT_USER_AGENT', 'PartInsight NYC Nightclub Scraper v1.0')

        # Initialize Reddit instance
        self.reddit = None
        self._initialize_reddit()

        # NYC nightclub related keywords
        self.keywords = [
            'nightclub', 'night club', 'club', 'nightlife',
            'DJ', 'dance club', 'lounge', 'bottle service',
            'EDM', 'house music', 'techno', 'rooftop bar'
        ]

        # NYC related subreddits
        self.target_subreddits = [
            'nyc',
            'AskNYC',
            'newyorkcity',
            'Manhattan',
            'Brooklyn',
            'Queens',
            'nightlife',
            'EDM',
            'Techno',
            'House'
            'avesNYC'
        ]

    def _initialize_reddit(self):
        """Initialize the Reddit API connection."""
        try:
            if not all([self.client_id, self.client_secret]):
                raise ValueError(
                    "Reddit API credentials not found. "
                    "Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET environment variables "
                    "or pass them to the constructor."
                )

            self.reddit = praw.Reddit(
                client_id=self.client_id,
                client_secret=self.client_secret,
                user_agent=self.user_agent
            )
            print(f"✓ Connected to Reddit API as read-only user")

        except Exception as e:
            print(f"✗ Failed to initialize Reddit API: {e}")
            raise

    def search_posts(self, query: str, subreddit: str = 'all',
                    limit: int = 100, time_filter: str = 'all') -> List[Dict]:
        """
        Search for posts matching a query.

        Args:
            query: Search query string
            subreddit: Subreddit to search in (default: 'all')
            limit: Maximum number of posts to retrieve
            time_filter: Time filter ('all', 'day', 'week', 'month', 'year')

        Returns:
            List of dictionaries containing post data
        """
        posts_data = []

        try:
            subreddit_obj = self.reddit.subreddit(subreddit)

            for post in subreddit_obj.search(query, limit=limit, time_filter=time_filter):
                post_data = self._extract_post_data(post)
                posts_data.append(post_data)

            print(f"✓ Found {len(posts_data)} posts for query: '{query}' in r/{subreddit}")

        except Exception as e:
            print(f"✗ Error searching posts: {e}")

        return posts_data

    def scrape_nyc_nightclubs(self, limit_per_subreddit: int = 50) -> pd.DataFrame:
        """
        Scrape NYC nightclub related posts from multiple subreddits.

        Args:
            limit_per_subreddit: Maximum posts to retrieve per subreddit

        Returns:
            DataFrame containing all scraped posts
        """
        all_posts = []

        print(f"Starting NYC nightclub data scraping...")
        print(f"Target subreddits: {', '.join(self.target_subreddits)}")

        for subreddit in self.target_subreddits:
            print(f"\nScraping r/{subreddit}...")

            # Search with nightclub-related keywords
            for keyword in ['NYC nightclub', 'Manhattan club', 'Brooklyn nightlife']:
                posts = self.search_posts(
                    query=keyword,
                    subreddit=subreddit,
                    limit=limit_per_subreddit,
                    time_filter='year'
                )
                all_posts.extend(posts)
                time.sleep(1)  # Rate limiting

        # Remove duplicates based on post ID
        unique_posts = {post['id']: post for post in all_posts}.values()
        df = pd.DataFrame(unique_posts)

        print(f"\n✓ Scraping complete! Total unique posts: {len(df)}")
        return df

    def get_hot_posts(self, subreddit: str, limit: int = 25) -> List[Dict]:
        """
        Get hot posts from a subreddit.

        Args:
            subreddit: Subreddit name
            limit: Number of posts to retrieve

        Returns:
            List of post data dictionaries
        """
        posts_data = []

        try:
            subreddit_obj = self.reddit.subreddit(subreddit)

            for post in subreddit_obj.hot(limit=limit):
                post_data = self._extract_post_data(post)
                posts_data.append(post_data)

            print(f"✓ Retrieved {len(posts_data)} hot posts from r/{subreddit}")

        except Exception as e:
            print(f"✗ Error getting hot posts: {e}")

        return posts_data

    def _extract_post_data(self, post) -> Dict:
        """
        Extract relevant data from a Reddit post.

        Args:
            post: PRAW submission object

        Returns:
            Dictionary containing post data
        """
        return {
            'id': post.id,
            'title': post.title,
            'author': str(post.author) if post.author else '[deleted]',
            'subreddit': str(post.subreddit),
            'created_utc': datetime.fromtimestamp(post.created_utc),
            'score': post.score,
            'upvote_ratio': post.upvote_ratio,
            'num_comments': post.num_comments,
            'text': post.selftext,
            'url': post.url,
            'permalink': f"https://reddit.com{post.permalink}",
            'is_video': post.is_video,
            'over_18': post.over_18,
            'spoiler': post.spoiler,
            'stickied': post.stickied,
            'link_flair_text': post.link_flair_text,
        }

    def get_post_comments(self, post_id: str, limit: int = 50) -> List[Dict]:
        """
        Get comments from a specific post.

        Args:
            post_id: Reddit post ID
            limit: Maximum number of comments to retrieve

        Returns:
            List of comment data dictionaries
        """
        comments_data = []

        try:
            submission = self.reddit.submission(id=post_id)
            submission.comments.replace_more(limit=0)  # Remove "MoreComments" objects

            for comment in submission.comments.list()[:limit]:
                comment_data = {
                    'comment_id': comment.id,
                    'post_id': post_id,
                    'author': str(comment.author) if comment.author else '[deleted]',
                    'created_utc': datetime.fromtimestamp(comment.created_utc),
                    'body': comment.body,
                    'score': comment.score,
                    'is_submitter': comment.is_submitter,
                    'permalink': f"https://reddit.com{comment.permalink}"
                }
                comments_data.append(comment_data)

            print(f"✓ Retrieved {len(comments_data)} comments from post {post_id}")

        except Exception as e:
            print(f"✗ Error getting comments: {e}")

        return comments_data

    def save_to_csv(self, data: pd.DataFrame, filename: str):
        """
        Save scraped data to CSV file.

        Args:
            data: DataFrame to save
            filename: Output filename
        """
        output_dir = 'data/reddit'
        os.makedirs(output_dir, exist_ok=True)

        filepath = os.path.join(output_dir, filename)
        data.to_csv(filepath, index=False)
        print(f"✓ Data saved to {filepath}")

    def save_to_json(self, data: List[Dict], filename: str):
        """
        Save scraped data to JSON file.

        Args:
            data: List of dictionaries to save
            filename: Output filename
        """
        output_dir = 'data/reddit'
        os.makedirs(output_dir, exist_ok=True)

        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=str)
        print(f"✓ Data saved to {filepath}")


def main():
    """
    Example usage of the Reddit scraper.
    """
    # Initialize scraper (credentials from environment variables)
    scraper = RedditNightclubScraper()

    # Example 1: Scrape NYC nightclub posts
    print("\n" + "="*60)
    print("Example 1: Scraping NYC Nightclub Data")
    print("="*60)
    df = scraper.scrape_nyc_nightclubs(limit_per_subreddit=25)

    if not df.empty:
        scraper.save_to_csv(df, f'nyc_nightclubs_{datetime.now().strftime("%Y%m%d")}.csv')

        # Display summary
        print(f"\nTop subreddits by post count:")
        print(df['subreddit'].value_counts().head(10))

        print(f"\nTop posts by score:")
        print(df.nlargest(5, 'score')[['title', 'score', 'subreddit']])

    # Example 2: Get hot posts from AskNYC
    print("\n" + "="*60)
    print("Example 2: Hot Posts from r/AskNYC")
    print("="*60)
    hot_posts = scraper.get_hot_posts('AskNYC', limit=10)

    if hot_posts:
        scraper.save_to_json(hot_posts, 'asknyc_hot_posts.json')

    # Example 3: Search for specific nightclub mentions
    print("\n" + "="*60)
    print("Example 3: Searching for Specific Venues")
    print("="*60)
    venues = ['Elsewhere', 'House of Yes', 'Avant Gardner', 'Nebula']

    for venue in venues:
        posts = scraper.search_posts(
            query=f'{venue} NYC',
            subreddit='nyc',
            limit=20,
            time_filter='year'
        )

        if posts:
            print(f"  {venue}: {len(posts)} mentions")


if __name__ == '__main__':
    """
    Before running, set up your Reddit API credentials:

    1. Go to https://www.reddit.com/prefs/apps
    2. Create a new application (script type)
    3. Set environment variables:
       export REDDIT_CLIENT_ID='your_client_id'
       export REDDIT_CLIENT_SECRET='your_client_secret'
       export REDDIT_USER_AGENT='PartInsight NYC Nightclub Scraper v1.0'

    Install dependencies:
       pip install praw pandas
    """
    main()
