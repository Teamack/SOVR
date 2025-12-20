# SOVR Startup Themes 🎨

Awesome startup sequences with multiple visual themes!

## Available Themes

### 🟢 Hacker (Default for Interactive Mode)
Elite hacker style with Matrix-inspired cascading effects:
- Green monochrome aesthetic
- Boot sequence animation
- System status panel

```bash
python -m app --theme hacker
```

### 🔵 Cyber (Default for Dev Agent)
Cyberpunk/futuristic style:
- Cyan and blue tones
- Clean box design
- Neural pathway references

```bash
python dev_agent_coordinator.py "your task" --theme cyber
```

### 🟣 Retro
80s/retro ASCII art vibes:
- Magenta/purple colors
- Classic terminal aesthetic
- Retro loading animations

```bash
python -m app --theme retro
```

### 🌈 Neon
Vibrant, randomized neon colors:
- Random color selection each run
- High contrast
- Festival vibes

```bash
python -m app --theme neon
```

### ⚪ Minimal
Clean, professional, minimal:
- No animations
- Simple box design
- Fastest startup

```bash
python -m app --theme minimal
```

### 🎲 Random
Randomly selects a theme each time:

```bash
python -m app --theme random
```

## Usage Examples

### Interactive Mode

```bash
# Default (hacker theme)
python -m app

# Specific theme
python -m app --theme cyber

# Random theme
python -m app --theme random

# No banner (fastest)
python -m app --no-banner
```

### Dev Agent Mode

```bash
# With cyber theme (default)
python dev_agent_coordinator.py "Add error handling"

# With different theme
python dev_agent_coordinator.py "Add logging" --theme neon

# No banner (CI/automation)
python dev_agent_coordinator.py "Fix bug" --no-banner
```

### Via sovr Command

```bash
# If installed with pip install -e .
sovr --theme hacker
sovr --theme random
```

## Theme Features

| Theme | Colors | Animation | Speed | Best For |
|-------|--------|-----------|-------|----------|
| Hacker | Green | ⚡⚡⚡ | Medium | Daily use, immersion |
| Cyber | Cyan | ⚡⚡ | Fast | Professional look |
| Retro | Magenta | ⚡⚡ | Medium | Fun, nostalgia |
| Neon | Rainbow | ⚡ | Medium | Visual variety |
| Minimal | White | None | ⚡⚡⚡ | Scripts, automation |
| Random | Varies | Varies | Varies | Surprise me! |

## Terminal Requirements

### Full Experience (Recommended)
- Terminal with true color support
- Python package `rich` installed (`pip install rich`)
- UTF-8 encoding

### Fallback Mode
Works without `rich` package:
- Basic ANSI colors
- Simplified animations
- ASCII-safe characters

## Disabling Startup

For scripts or CI/CD:

```bash
# Skip banner entirely
python -m app --no-banner

# Or set environment variable
export SOVR_NO_BANNER=1
python -m app
```

## Customizing Themes

Themes are defined in `app/startup_themes.py`. Each theme is a class:

```python
from app.startup_themes import StartupTheme

class MyCustomTheme(StartupTheme):
    def print_banner(self):
        # Your custom banner here
        pass

    def print_system_info(self, project_root):
        # Your custom system info
        pass

# Register your theme
from app.startup_themes import THEMES
THEMES["custom"] = MyCustomTheme
```

## Screenshots

### Hacker Theme
```
█████████████████████████████████████████████████████████████████████

   ███████╗ ██████╗ ██╗   ██╗██████╗
   ██╔════╝██╔═══██╗██║   ██║██╔══██╗
   ███████╗██║   ██║██║   ██║██████╔╝
   ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗
   ███████║╚██████╔╝ ╚████╔╝ ██║  ██║
   ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝

   [ AI DEVELOPMENT DEPARTMENT v0.1.0 ]

█████████████████████████████████████████████████████████████████████

⚡ Initializing quantum processors...
🔐 Activating constitutional firewall...
🧠 Loading neural network matrices...
📊 Syncing memory grid...
✨ Calibrating learning algorithms...
🚀 System ready - SOVR online
```

### Cyber Theme
```
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║   ███████╗ ██████╗ ██╗   ██╗██████╗                              ║
║   ██╔════╝██╔═══██╗██║   ██║██╔══██╗                             ║
║   ███████╗██║   ██║██║   ██║██████╔╝                             ║
║   ╚════██║██║   ██║╚██╗ ██╔╝██╔══██╗                             ║
║   ███████║╚██████╔╝ ╚████╔╝ ██║  ██║                             ║
║   ╚══════╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝                             ║
║                                                                   ║
║   Self-Optimizing Versioning Repository                          ║
║   AI Development Department • v0.1.0                             ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝

⚡ Initializing neural pathways...
✓ Memory grid online
✓ Constitutional firewall active
✓ Learning engine ready
```

## Tips

1. **Use `random` for variety**: `python -m app --theme random`
2. **CI/CD**: Always use `--no-banner` in scripts
3. **Slow terminal?**: Use `--theme minimal` for fastest startup
4. **Want more themes?**: Edit `app/startup_themes.py` and PR them!

## FAQ

**Q: Why doesn't my theme look right?**
A: Install `rich` for full experience: `pip install rich`

**Q: Can I make my own theme?**
A: Yes! See "Customizing Themes" section above.

**Q: Does this slow down SOVR?**
A: No, banners add ~0.5-1 second. Use `--no-banner` to skip.

**Q: Which theme is the coolest?**
A: Try them all with `--theme random`! Our favorite is `hacker`.

---

**Built by Teamack** | SOVR v0.1.0
