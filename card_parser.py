import csv
import re
import requests
import time
from bs4 import BeautifulSoup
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

    def __hash__(self):
        return hash(self.name)

def scryfall_request(text):
    response = requests.get("https://api.scryfall.com/" + text, 
                headers={"User-Agent":"MTGProxyPrinter","Accept":"*/*"})

    # Space out requests
    time.sleep(0.05)

    return response.json()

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

def csv_parser(file:str, debug=None) -> list[Card]:
    file = open(file, "r")
    reader = csv.DictReader(file)
    result = []
    for row in reader:
        result.append(Card(row['name'], set=row['set'], cardID=row['id'], cost=row['cost']))
    return result

def mox_parser(file:str, debug=None) -> list[Card]:
    file = open(file, "r")
    result = []
    for line in file:
        mox = re.match(r"(^[1-9]+) (([A-Z]|[a-z]| |/|,|-|')+) \((.+)\) (([0-9]|-|[A-Z])*.?)( \*[A-Z]+\*)*( #[A-z ]*)*\n", line + "\n")
        mox_foils = re.findall(r"\*([A-Z]+)\**", line + "\n")
        mox_tags = re.findall(r"#([A-z]+)*", line + "\n")
        if (mox != None):
            result.append(Card(mox.group(2), int(mox.group(1)), mox.group(4), mox.group(5), mox_tags, mox_foils))
        elif (line != "\n"):
            debug(line[:-1])
    file.close()
    return result

def bulk_parser(file:str, debug=None) -> list[Card]:
    file = open(file, "r")
    result = []
    for line in file:
        if (line[-1] == '\n'):
            result.append(Card(line[2:-1], int(line[0])))
        else:
            result.append(Card(line[2:], int(line[0])))
    file.close()
    return result

def to_html(cards:list[Card], file:str):
    file = open(file, "w")
    file.write('<!DOCTYPE html>\n<html>\n<body>\n')
    for card in cards:
        req = search_request(set=card.set, id=card.cardID)
        if (req['layout']=='transform') | (req['layout']=='reversible_card'):
            file.writelines([
                '<img src='+ req['card_faces'][0]['image_uris']['normal'] +' width="240" height="336">\n',
                '<img src='+ req['card_faces'][1]['image_uris']['normal'] +' width="240" height="336">\n'])
        else:
            file.write('<img src='+ req['image_uris']['normal'] +' width="240" height="336">\n')
    file.write('</html>')
    file.close()

def to_csv(cards:list[Card], file:str):
    file = open(file, "w")
    file.write('name,set,id,cost\n')
    for card in cards:
        if (card.cost == -1.00):
            if ('E' in card.foils):
                card.cost = search_request(card.set, card.cardID)['prices']['usd_etched']
            elif ('F' in card.foils):
                card.cost = search_request(card.set, card.cardID)['prices']['usd_foil']
            else:
                card.cost = search_request(card.set, card.cardID)['prices']['usd']
        file.write("\"" + card.name + "\"," + card.set + "," + card.cardID + "," + str(card.cost) + "\n")
    file.close

def to_bulk (cards:list[Card], file:str):
    file = open(file, "w")
    for card in cards:
        file.write(str(card.quantity) + " " + card.name + " [" + card.set + "] " + str(card.cardID) + "\n")
    file.close

def by_set (cards:list[Card], file:str, sets:list[str]):
    file = open(file, "w")
    for set in sets:
        file.write("## " + set + "\n")
        for card in cards:
            req = fuzzy_request(card.name, set)
            if (req['object'] == 'card'):
                file.write(str(card.quantity) + ' ' + card.name + ' (' + set + ')\n')
        file.write("\n")
    file.close
    return

def get_alchemist_list(cards:list[Card]) -> list[Card]:
    error = []
    stock = []
    links = []
    for i in cards:
        link = get_alchemist_link(search_request(i.set, i.cardID))
        curr = check_alchemist_link(link)
        if (curr > 0):
            stock.append(i)
            links.append(link)
            print(link)
        elif (curr == -2.00):
            error.append(link)
    return stock

def get_alchemist_link(req:json) -> str:
    string = " ".join(req['name'].split(" // "))
    if (req['set'] == 'sld'):
        string = string + req['collector_number']
    string = "-".join([v for v in string.split(" ") + req.get('frame_effects', [""])[:-1] if v != 'legendary' and v != 'inverted']) + " " + req['set_name'] + " " + req['set']
    string = re.sub(r'[^a-zA-Z0-9\- ]', '', string)
    string = re.sub(r'[^a-zA-Z0-9\-]', '-', string)
    return 'https://alchemistsrefuge.shop/products/' + string

def check_alchemist_link(link:str) -> float:
    req = BeautifulSoup(requests.get(link).text, 'html.parser')
    if req.find('p', 'error-code') == None:
        if (json.loads(req.find('shopify-payment-terms')['shopify-meta'])['variants'][0]['available']):
            return float(json.loads(req.find('shopify-payment-terms')['shopify-meta'])['variants'][0]['full_price'][1:])
        return -1.00
    return -2.00

def populate_cost(cards:list[Card]) -> list[Card]:
    for i in cards:
        if ('E' in i.foils):
            i.cost = float(search_request(i.set, i.cardID)['prices']['usd_foil'])
        elif ('F' in i.foils):
            i.cost = float(search_request(i.set, i.cardID)['prices']['usd_etched'])
        else:
            i.cost = float(search_request(i.set, i.cardID)['prices']['usd'])
    return cards

def print_transform_proxies(file:str, cards:list[Card]):
    file = open(file, "w")
    file.write('<!DOCTYPE html>\n')
    file.write('<html>\n')
    file.write('    <head>\n')
    file.write('        <link rel=\'stylesheet\' href=\'card.css\'>\n')
    file.write('    </head>\n')
    file.write('    <body class = \'container\'>\n')
    j = 0
    for card in cards:
        d = search_request(set=card.set, id=card.cardID)

        j+=1

        file.write('        <div class = "card">\n')

        # Top Offset
        file.write('            <div class="offset1"></div>\n')

        # Text 1
        file.write('            <div class="text1 text-general">\n')
        file.write(f'                <div>{d["card_faces"][0]['name']}</div>\n')
        if ('mana_cost' in d['card_faces'][0]):
            file.write(f'                <div class="cost">{d['card_faces'][0]['mana_cost']}</div>\n')
        file.write('            </div>\n')

        # Text 2
        file.write('            <div class="text2 text-general">\n')
        for ability in repr(d['card_faces'][0]['oracle_text'])[1:-1].split('\\n'):
            file.write(f'                <div>{ability}</div>\n')
        if ('power' in d['card_faces'][0] and 'toughness' in d['card_faces'][0]):
            file.write(f'                <div class="power">{d['card_faces'][0]['power']}/{d['card_faces'][0]['toughness']}</div>\n')
        file.write('            </div>\n')
        
        # Text 3
        file.write('            <div class="text3 text-general">\n')
        file.write(f'                <div>{d["card_faces"][1]['name']}</div>\n')
        if ('mana_cost' in d['card_faces'][1]):
            file.write(f'                <div class="cost">{d['card_faces'][1]['mana_cost']}</div>\n')
        file.write('            </div>\n')

        # Text 4
        file.write('            <div class="text4 text-general">\n')
        for ability in repr(d['card_faces'][1]['oracle_text'])[1:-1].split('\\n'):
            file.write(f'                <div>{ability}</div>\n')
        if ('power' in d['card_faces'][1] and 'toughness' in d['card_faces'][1]):
            file.write(f'                <div class="power">{d['card_faces'][1]['power']}/{d['card_faces'][1]['toughness']}</div>\n')
        file.write('            </div>\n')
        
        # Bottom Offset
        file.write('            <div class="offset2"></div>\n')
        
        file.write('        </div>\n')

        if j==6:
            j = 0
            file.write('        <div class="offset3"></div>\n')
            file.write('        <div class="offset3"></div>\n')
            file.write('        <div class="offset3"></div>\n')

    file.write('    </body>\n')
    file.write('</html>\n')
    file.close
    return