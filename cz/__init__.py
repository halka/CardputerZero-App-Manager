"""App management tool for the CardputerZero.

Parts that run on your computer:
    cli        command line handling
    web        server for the browser page
    catalog    store catalog
    inventory  what is installed on the device
    installer  install and update
    remover    remove
    tasks      reconnecting and result summary
    progress   progress output
    report     lists of targets and apps
    device     device and link status
    ssh        SSH connection

Parts that build the bash run on the device:
    scripts    install and remove scripts
    snippets   shared pieces (dpkg repair, Wi-Fi, swap)
"""
