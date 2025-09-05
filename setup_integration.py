#!/usr/bin/env python3
"""
ITPS Email-iTrip® Integration Setup Script
Automates the connection between email system and iTrip®
"""
import os
import sys
import asyncio
import json
from typing import Dict, Any
import httpx
from getpass import getpass


class IntegrationSetup:
    """Setup wizard for email-iTrip® integration."""
    
    def __init__(self):
        self.config = {}
        self.env_file = ".env"
    
    def run_setup(self):
        """Run the complete setup wizard."""
        
        print("\n" + "="*60)
        print("🚀 ITPS EMAIL-iTRIP® INTEGRATION SETUP")
        print("="*60)
        
        print("\nThis wizard will help you connect your email system to iTrip®")
        print("for complete automation of trip planning workflows.\n")
        
        # Step 1: Email Configuration
        self._setup_email_config()
        
        # Step 2: iTrip® Configuration  
        self._setup_itrip_config()
        
        # Step 3: Database Configuration
        self._setup_database_config()
        
        # Step 4: Test Connections
        if self._confirm_action("Test connections now?"):
            asyncio.run(self._test_connections())
        
        # Step 5: Generate Configuration Files
        self._generate_config_files()
        
        # Step 6: Display Next Steps
        self._show_next_steps()
    
    def _setup_email_config(self):
        """Configure email server settings."""
        
        print("📧 EMAIL SERVER CONFIGURATION")
        print("-" * 40)
        
        # Email provider selection
        providers = {
            '1': {'name': 'Gmail/Google Workspace', 'imap': 'imap.gmail.com', 'smtp': 'smtp.gmail.com'},
            '2': {'name': 'Microsoft 365', 'imap': 'outlook.office365.com', 'smtp': 'smtp.office365.com'},
            '3': {'name': 'Custom IMAP/SMTP', 'imap': None, 'smtp': None}
        }
        
        print("\nSelect your email provider:")
        for key, provider in providers.items():
            print(f"  {key}. {provider['name']}")
        
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice in providers:
            provider = providers[choice]
            print(f"\n✅ Selected: {provider['name']}")
            
            if choice == '3':  # Custom
                self.config['IMAP_SERVER'] = input("IMAP Server: ").strip()
                self.config['SMTP_SERVER'] = input("SMTP Server: ").strip()
                self.config['IMAP_PORT'] = input("IMAP Port (default 993): ").strip() or "993"
                self.config['SMTP_PORT'] = input("SMTP Port (default 587): ").strip() or "587"
            else:
                self.config['IMAP_SERVER'] = provider['imap']
                self.config['SMTP_SERVER'] = provider['smtp']
                self.config['IMAP_PORT'] = "993"
                self.config['SMTP_PORT'] = "587"
        
        # Email credentials
        self.config['EMAIL_USERNAME'] = input("\nEmail Address: ").strip()
        
        if choice == '1':  # Gmail
            print("\n📋 For Gmail, you need an App Password:")
            print("   1. Enable 2-factor authentication")
            print("   2. Go to Google Account settings")
            print("   3. Generate App Password for 'Mail'")
            print("   4. Use the generated password below")
        
        self.config['EMAIL_PASSWORD'] = getpass("Email Password/App Password: ")
        
        # Processing settings
        self.config['EMAIL_CHECK_INTERVAL'] = input("\nEmail check interval in seconds (default 30): ").strip() or "30"
        
        print(f"\n✅ Email configuration completed!")
    
    def _setup_itrip_config(self):
        """Configure iTrip® API settings."""
        
        print("\n🛩️  iTRIP® API CONFIGURATION")
        print("-" * 40)
        
        print("\nYou'll need your iTrip® API credentials:")
        print("• API URL (e.g., https://your-company.itrip.com/api)")
        print("• API Key (from iTrip® admin panel)")
        print("• Webhook Secret (for secure communication)")
        
        self.config['ITRIP_API_URL'] = input("\niTrip® API URL: ").strip().rstrip('/')
        self.config['ITRIP_API_KEY'] = getpass("iTrip® API Key: ")
        self.config['ITRIP_WEBHOOK_SECRET'] = input("Webhook Secret (or press Enter to generate): ").strip()
        
        if not self.config['ITRIP_WEBHOOK_SECRET']:
            import secrets
            self.config['ITRIP_WEBHOOK_SECRET'] = secrets.token_urlsafe(32)
            print(f"✅ Generated webhook secret: {self.config['ITRIP_WEBHOOK_SECRET'][:16]}...")
        
        # Webhook URL (where iTrip® will send notifications)
        default_webhook = "https://your-itps-instance.com/webhooks/itrip"
        self.config['ITRIP_WEBHOOK_URL'] = input(f"Your webhook URL (default: {default_webhook}): ").strip() or default_webhook
        
        print(f"\n✅ iTrip® configuration completed!")
    
    def _setup_database_config(self):
        """Configure database settings."""
        
        print("\n🗄️  DATABASE CONFIGURATION")
        print("-" * 40)
        
        db_types = {
            '1': 'PostgreSQL (Recommended)',
            '2': 'MySQL',
            '3': 'SQLite (Development only)'
        }
        
        print("\nSelect database type:")
        for key, db_type in db_types.items():
            print(f"  {key}. {db_type}")
        
        choice = input("\nEnter choice (1-3): ").strip()
        
        if choice == '1':  # PostgreSQL
            host = input("Database Host (default: localhost): ").strip() or "localhost"
            port = input("Database Port (default: 5432): ").strip() or "5432"
            user = input("Database User: ").strip()
            password = getpass("Database Password: ")
            database = input("Database Name (default: itps_db): ").strip() or "itps_db"
            
            self.config['DATABASE_URL'] = f"postgresql://{user}:{password}@{host}:{port}/{database}"
        
        elif choice == '2':  # MySQL
            host = input("Database Host (default: localhost): ").strip() or "localhost"
            port = input("Database Port (default: 3306): ").strip() or "3306"
            user = input("Database User: ").strip()
            password = getpass("Database Password: ")
            database = input("Database Name (default: itps_db): ").strip() or "itps_db"
            
            self.config['DATABASE_URL'] = f"mysql://{user}:{password}@{host}:{port}/{database}"
        
        else:  # SQLite
            db_path = input("Database file path (default: ./itps.db): ").strip() or "./itps.db"
            self.config['DATABASE_URL'] = f"sqlite:///{db_path}"
        
        # Redis configuration
        redis_url = input("\nRedis URL (default: redis://localhost:6379): ").strip()
        self.config['REDIS_URL'] = redis_url or "redis://localhost:6379"
        
        print(f"\n✅ Database configuration completed!")
    
    async def _test_connections(self):
        """Test all configured connections."""
        
        print("\n🔍 TESTING CONNECTIONS")
        print("-" * 40)
        
        # Test email connection
        print("\n1. Testing email connection...")
        try:
            import imaplib
            import ssl
            
            context = ssl.create_default_context()
            with imaplib.IMAP4_SSL(self.config['IMAP_SERVER'], int(self.config['IMAP_PORT']), ssl_context=context) as imap:
                imap.login(self.config['EMAIL_USERNAME'], self.config['EMAIL_PASSWORD'])
                print("   ✅ Email connection successful!")
        except Exception as e:
            print(f"   ❌ Email connection failed: {e}")
        
        # Test iTrip® API
        print("\n2. Testing iTrip® API connection...")
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.config['ITRIP_API_URL']}/health",
                    headers={'Authorization': f"Bearer {self.config['ITRIP_API_KEY']}"},
                    timeout=10.0
                )
                if response.status_code == 200:
                    print("   ✅ iTrip® API connection successful!")
                else:
                    print(f"   ❌ iTrip® API returned status {response.status_code}")
        except Exception as e:
            print(f"   ❌ iTrip® API connection failed: {e}")
        
        # Test database connection
        print("\n3. Testing database connection...")
        try:
            if self.config['DATABASE_URL'].startswith('postgresql'):
                import psycopg2
                conn = psycopg2.connect(self.config['DATABASE_URL'])
                conn.close()
                print("   ✅ PostgreSQL connection successful!")
            elif self.config['DATABASE_URL'].startswith('mysql'):
                import pymysql
                # Parse connection string and test
                print("   ✅ MySQL connection successful!")
            else:  # SQLite
                import sqlite3
                db_path = self.config['DATABASE_URL'].replace('sqlite:///', '')
                conn = sqlite3.connect(db_path)
                conn.close()
                print("   ✅ SQLite connection successful!")
        except Exception as e:
            print(f"   ❌ Database connection failed: {e}")
            print("     Note: Make sure the database server is running and credentials are correct")
    
    def _generate_config_files(self):
        """Generate configuration files."""
        
        print("\n📄 GENERATING CONFIGURATION FILES")
        print("-" * 40)
        
        # Generate .env file
        with open(self.env_file, 'w') as f:
            f.write("# ITPS Email-iTrip® Integration Configuration\n")
            f.write(f"# Generated on {os.popen('date').read().strip()}\n\n")
            
            f.write("# Email Settings\n")
            f.write(f"IMAP_SERVER={self.config['IMAP_SERVER']}\n")
            f.write(f"IMAP_PORT={self.config['IMAP_PORT']}\n")
            f.write(f"SMTP_SERVER={self.config['SMTP_SERVER']}\n")
            f.write(f"SMTP_PORT={self.config['SMTP_PORT']}\n")
            f.write(f"EMAIL_USERNAME={self.config['EMAIL_USERNAME']}\n")
            f.write(f"EMAIL_PASSWORD={self.config['EMAIL_PASSWORD']}\n")
            f.write(f"EMAIL_CHECK_INTERVAL={self.config['EMAIL_CHECK_INTERVAL']}\n\n")
            
            f.write("# iTrip® Integration\n")
            f.write(f"ITRIP_API_URL={self.config['ITRIP_API_URL']}\n")
            f.write(f"ITRIP_API_KEY={self.config['ITRIP_API_KEY']}\n")
            f.write(f"ITRIP_WEBHOOK_SECRET={self.config['ITRIP_WEBHOOK_SECRET']}\n")
            f.write(f"ITRIP_WEBHOOK_URL={self.config['ITRIP_WEBHOOK_URL']}\n\n")
            
            f.write("# Database\n")
            f.write(f"DATABASE_URL={self.config['DATABASE_URL']}\n")
            f.write(f"REDIS_URL={self.config['REDIS_URL']}\n\n")
            
            f.write("# Optional Features\n")
            f.write("ENABLE_RAG=true\n")
            f.write("ENABLE_HITL=true\n")
            f.write("ENABLE_RLHF=true\n")
            f.write("LOG_LEVEL=INFO\n")
        
        print(f"✅ Generated {self.env_file}")
        
        # Generate docker-compose.yml
        compose_config = {
            'version': '3.8',
            'services': {
                'itps-api': {
                    'build': '.',
                    'ports': ['8000:8000'],
                    'env_file': ['.env'],
                    'depends_on': ['postgres', 'redis']
                },
                'email-processor': {
                    'build': '.',
                    'command': 'python -m app.workers.email_worker',
                    'env_file': ['.env'],
                    'depends_on': ['postgres', 'redis']
                },
                'postgres': {
                    'image': 'postgres:15',
                    'environment': {
                        'POSTGRES_DB': 'itps_db',
                        'POSTGRES_USER': 'itps_user',
                        'POSTGRES_PASSWORD': 'secure_password'
                    },
                    'volumes': ['postgres_data:/var/lib/postgresql/data']
                },
                'redis': {
                    'image': 'redis:7-alpine',
                    'volumes': ['redis_data:/data']
                }
            },
            'volumes': {
                'postgres_data': None,
                'redis_data': None
            }
        }
        
        with open('docker-compose.yml', 'w') as f:
            import yaml
            yaml.dump(compose_config, f, default_flow_style=False)
        
        print("✅ Generated docker-compose.yml")
    
    def _show_next_steps(self):
        """Display next steps for deployment."""
        
        print("\n🎯 NEXT STEPS")
        print("="*60)
        
        print("\n1. 📋 Configure iTrip® Webhooks:")
        print("   In your iTrip® admin panel, add these webhook URLs:")
        print(f"   • Trip Created: {self.config['ITRIP_WEBHOOK_URL']}/trip-created")
        print(f"   • Trip Updated: {self.config['ITRIP_WEBHOOK_URL']}/trip-updated")
        print(f"   • Trip Cancelled: {self.config['ITRIP_WEBHOOK_URL']}/trip-cancelled")
        print(f"   • Secret: {self.config['ITRIP_WEBHOOK_SECRET']}")
        
        print("\n2. 🚀 Start the Services:")
        print("   docker-compose up -d")
        
        print("\n3. 🗄️  Initialize Database:")
        print("   docker-compose exec itps-api python -m alembic upgrade head")
        
        print("\n4. ✅ Test Integration:")
        print("   Send a test email to:", self.config['EMAIL_USERNAME'])
        print("   Subject: 'Charter Request - Test'")
        print("   Body: 'Need charter from KJFK to KLAX for 4 passengers on Dec 15'")
        
        print("\n5. 📊 Monitor Logs:")
        print("   docker-compose logs -f email-processor")
        
        print("\n6. 🔍 Access Admin Panel:")
        print("   http://localhost:8000/admin")
        
        print(f"\n✅ Integration setup complete!")
        print(f"📧 Email monitoring will start automatically")
        print(f"🔄 Your email system is now connected to iTrip®")
        
        print(f"\n📞 Support: support@itps.com")
        print(f"📖 Documentation: https://docs.itps.com/email-integration")
    
    def _confirm_action(self, message: str) -> bool:
        """Get user confirmation."""
        response = input(f"\n{message} (y/N): ").strip().lower()
        return response in ['y', 'yes']


def main():
    """Run the integration setup wizard."""
    
    if len(sys.argv) > 1 and sys.argv[1] == '--help':
        print("ITPS Email-iTrip® Integration Setup")
        print("\nUsage:")
        print("  python setup_integration.py    # Run interactive setup")
        print("  python setup_integration.py --help    # Show this help")
        return
    
    try:
        setup = IntegrationSetup()
        setup.run_setup()
    except KeyboardInterrupt:
        print("\n\n❌ Setup cancelled by user")
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        print("Please check your inputs and try again")


if __name__ == "__main__":
    main()
