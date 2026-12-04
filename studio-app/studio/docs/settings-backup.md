title: Backup and export
section: app_prefs
Makes one zip of all your videos. Project files, your uploaded media and the Library with presets and defaults are included by default. Generated voice audio and rendered videos are off by default because they are large; the caption timings in the project files depend on the audio, so turn it on if you want a restore without making clips again.

Never included: the settings file, your voice sample clips and the Wikimedia contact. manifest.json inside the zip lists every file with its size and sha256, the app version and the date.

Downloading a large zip through the Colab link is untested.
