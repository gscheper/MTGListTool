from card_parser import *
import requests
from random import shuffle
import json

def alchemist():
    sets = [ 'avr', 'dka', 'emn', 'inr', 'isd', 'mic', 'mid', 'vow' ]
    cards = []
    for i in sets:
        cards = cards + mox_parser(f'./instance/isdcube/{i}.mox')
    d = get_alchemist_list(cards)
    for i in d:
        print(i)

def rochester():
    cards = bulk_parser('tcgorder.txt')
    m = bulk_parser('rochester/millennium.txt')
    w = bulk_parser('rochester/warpgate.txt')
    o = bulk_parser('rochester/monstergames.txt')
    c = bulk_parser('rochester/CardCastlegms.txt')
    notfound = []
    for i in cards:
        #print(i)
        #print(f"Millenium: {i in m}")
        #print(f"Warp Gate: {i in w}\n")
        if (i not in m and i not in w and i not in o and i not in c):
            notfound.append(i)
    for i in notfound:
        print(i)

def main():
    print_transform_proxies('instance/index.html', csv_parser('instance/innistradtransform.csv'))
    #for i in scryfall_request('/symbology')['data']:
    #    print(i)

if __name__=="__main__":
    main()