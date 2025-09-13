import csv
import re
import requests
import time
from bs4 import BeautifulSoup
import requests
import json

class Card:
    def __init__(self, name, quantity=1, set="", cardID=-1, tags=[], foils=[], cost=-1.00):
        self.name = name
        self.quantity = quantity
        self.set = set
        self.cardID = cardID
        self.tags = tags
        self.foils = foils
        self.cost = float(cost)
    
    def __str__(self):
        return self.name
    
    def __eq__(self, other):
        if isinstance(other, Card):
            return self.name == other.name
        return False

def standard_card_request(text):
    response = requests.get("https://api.scryfall.com/cards/" + text, 
                headers={"User-Agent":"MTGProxyPrinter","Accept":"*/*"})
    
    # Space out requests
    time.sleep(0.05)

    return response.json()

def fuzzy_request(card_name="Demonic Tutor", set="STA"):
    # Make request
    return standard_card_request("named?fuzzy="+card_name+"&set="+set)

def search_request(set="STA", id="90") -> dict:
    # Make request
    return standard_card_request(set + "/" + id + "")

def csv_parser(file):
    file = open(file, "r")
    reader = csv.DictReader(file)
    result = []
    for row in reader:
        result.append(Card(row['name'], set=row['set'], cardID=row['id'], cost=row['cost']))
    file.close()
    return result

def mox_parser(file):
    file = open(file, "r")
    result = []
    for line in file:
        mox = re.match(r"(^[1-9]+) (([A-Z]|[a-z]| |/|,|-|')+) \((.+)\) (([0-9]|-|[A-Z])*.?)( \*[A-Z]+\*)*( #[A-z]*)*\n", line + "\n")
        mox_foils = re.findall(r"\*([A-Z]+)\**", line + "\n")
        mox_tags = re.findall(r"#([A-z]+)*", line + "\n")
        if (mox != None):
            result.append(Card(mox.group(2), int(mox.group(1)), mox.group(4), mox.group(5), mox_tags, mox_foils))
    file.close()

    return result

def bulk_parser(file):
    file = open(file, "r")
    result = []
    for line in file:
        if (line[-1] == '\n'):
            result.append(Card(line[2:-1], int(line[0])))
        else:
            result.append(Card(line[2:], int(line[0])))
    file.close()

    return result

def to_html(cards, file_name):
    file = open(file_name, "w")
    file.write('<!DOCTYPE html>\n<html>\n<body>\n')
    for card in cards:
        print(card)
        req = search_request(set=card.set, id=card.cardID)
        if (req['layout']=='transform') | (req['layout']=='reversible_card'):
            file.writelines([
                '<img src='+ req['card_faces'][0]['image_uris']['normal'] +' width="240" height="336">\n',
                '<img src='+ req['card_faces'][1]['image_uris']['normal'] +' width="240" height="336">\n'])
        else:
            file.write('<img src='+ req['image_uris']['normal'] +' width="240" height="336">\n')
    file.write('</html>')
    file.close()

def to_csv(cards, file_name):
    file = open(file_name, "w")
    file.write('name,set,id,cost\n')
    for card in cards:
        print(card)
        if (card.cost == -1.00):
            if ('E' in card.foils):
                card.cost = search_request(card.set, card.cardID)['prices']['usd_etched']
            elif ('F' in card.foils):
                card.cost = search_request(card.set, card.cardID)['prices']['usd_foil']
            else:
                card.cost = search_request(card.set, card.cardID)['prices']['usd']
        file.write("\"" + card.name + "\"," + card.set + "," + card.cardID + "," + str(card.cost) + "\n")
    file.close

def to_bulk (cards, file_name):
    file = open(file_name, "w")
    for card in cards:
        print(card)
        file.write(str(card.quantity) + " " + card.name + " [" + card.set + "] " + str(card.cardID) + "\n")
    file.close

def by_set (cards, file_name, sets):
    file = open(file_name, "w")
    for set in sets:
        file.write("## " + set + "\n")
        for card in cards:
            req = fuzzy_request(card.name, set)
            if (req['object'] == 'card'):
                file.write(str(card.quantity) + ' ' + card.name + ' (' + set + ')\n')
        file.write("\n")
    file.close
    return

def get_alchemist_link(work:Card) -> str:
    refuge = 'https://alchemistsrefuge.shop/products/'
    req3 = search_request(work.set, work.cardID)

    string = ' '.join(req3['name'].split(" // "))
    string = re.sub(r'[^a-zA-Z0-9\- ]', '', string)
    if (req3['set'] == 'sld'):
        string = string + " " + work.cardID
    string = "-".join([v for v in string.split(" ") + req3.get('frame_effects', [""])[:-1] if v != 'legendary'])
    string = "-".join(string.split("-") + re.sub(r'[^a-zA-Z0-9 ]', '', req3['set_name']).split(" "))
    string = string + "-" + req3['set']

    return refuge + string

def check_alchemist_link(work:str) -> float:
    req = BeautifulSoup(requests.get(work).text, 'html.parser')
    if req.find('p', 'error-code') == None:
        if (json.loads(req.find('shopify-payment-terms')['shopify-meta'])['variants'][0]['available']):
            return float(json.loads(req.find('shopify-payment-terms')['shopify-meta'])['variants'][0]['full_price'][1:])
        return -1.00
    return -2.00

def get_alchemist_list(card_list:list[Card]) -> tuple[list[str], list[Card], list[str]]:
    error = []
    stock = []
    links = []
    for i in card_list:
        link = get_alchemist_link(i)
        curr = check_alchemist_link(link)
        if (curr > 0):
            stock.append()
            links.append(link)
            in_stock += 1
        elif (curr == -2.00):
            error.append(link)
    return (error, stock, links)