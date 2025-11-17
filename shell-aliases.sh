# CloserAI - Mac Shell Aliases
# Add these to your ~/.zshrc for quick access

# Navigate to project
alias cdcloser='cd "/Users/ouzema/Albert School/Albert projects/closerAi"'

# Start the app
alias closer-start='cd "/Users/ouzema/Albert School/Albert projects/closerAi" && ./start.sh'

# Show quick reference
alias closer-help='cd "/Users/ouzema/Albert School/Albert projects/closerAi" && ./commands.sh'

# Activate virtual environment
alias closer-activate='cd "/Users/ouzema/Albert School/Albert projects/closerAi" && source venv/bin/activate'

# Run tests
alias closer-test='cd "/Users/ouzema/Albert School/Albert projects/closerAi" && source venv/bin/activate && python test_full_workflow.py'

# To use these aliases:
# 1. Copy the contents of this file
# 2. Open your ~/.zshrc file: nano ~/.zshrc
# 3. Paste at the end
# 4. Save and run: source ~/.zshrc
# 5. Now you can use: closer-start, closer-help, etc.
