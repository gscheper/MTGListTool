from card_parser import *
from bs4 import BeautifulSoup
import requests

def main():
    #by_set(mox_parser(
    #    'instance/input.txt'), 
    #    'instance/output.md', 
    #    ["ISD", "DKA", "AVR", "SOI", "EMN", "MID", "VOW", "VIC", "MID", "MIC"])
    
    response = standard_card_request("search?q=oracletag%3Ahate-black+game%3Apaper+commander%3Agw&order=usd")
    
    for i in range(67):
        print("1 " + response['data'][i]['name'])

    return

if __name__=="__main__":
    main()