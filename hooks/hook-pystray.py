# Keep the LGPL library replaceable as ordinary source in the onedir build.
module_collection_mode = {'pystray': 'py'}
hiddenimports = ['pystray._win32', 'pystray._util.win32']
