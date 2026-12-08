from __future__ import annotations
import base64
import json
import os
import re
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlencode, urlparse
import requests

try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except Exception:
    pass
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
except ImportError:
    Cipher = algorithms = modes = None
try:
    from Crypto.Cipher import AES as CryptoAES
except ImportError:
    CryptoAES = None
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    try:
        sys.path.append("..")
        from base.spider import Spider as _BaseSpider
    except Exception:
        class _BaseSpider:
            pass

if Cipher is not None:
    AES_BACKEND = "cryptography"
elif CryptoAES is not None:
    AES_BACKEND = "pycryptodome"
else:
    AES_BACKEND = "none"

_BRAND_B64 = "VEct54G16aOO"
SITE = "https://mjv015.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
MEDIA_UA = UA
CATEGORY_TREE = [{'type_id': 'chinese', 'type_name': '中文字幕AV', 'subcategories': {'key': 'genre', 'name': 'Genre', 'value': [['Variety', '1/Variety'], ['Lesbian', '2/Lesbian'], ['Picking Up Girls', '3/Picking Up Girls'], ['Outdoor', '4/Outdoor'], ['Idol & Celebrity', '5/Idol & Celebrity'], ['Other Fetishes', '6/Other Fetishes'], ['Incest', '7/Incest'], ['Big Tits Lover', '8/Big Tits Lover'], ['Couple', '9/Couple'], ['Gay', '10/Gay'], ['Nymphomaniac', '11/Nymphomaniac'], ['Voyeur', '12/Voyeur'], ['Foot Fetish', '13/Foot Fetish'], ['Others', '14/Others'], ['Molester', '15/Molester'], ['Reverse Pick Up', '16/Reverse Pick Up'], ['Sex Slave', '17/Sex Slave'], ['Dance', '18/Dance'], ['Hermaphrodite', '19/Hermaphrodite'], ['Older & Younger Sister', '20/Older & Younger Sister'], ['Adultery', '21/Adultery'], ['Rough Sex', '22/Rough Sex'], ['School', '23/School'], ['Pranks', '24/Pranks'], ['Daydream', '25/Daydream'], ['Cruelty', '26/Cruelty'], ['Drunk Girl', '27/Drunk Girl'], ['Virgin', '28/Virgin'], ['Massage Parlor', '29/Massage Parlor'], ['Sexy', '30/Sexy'], ['Lesbian Kissing', '31/Lesbian Kissing'], ['Sports', '32/Sports'], ['Tickling', '33/Tickling'], ['Cheating Wife', '34/Cheating Wife'], ['Shotacon', '35/Shotacon'], ['Cherry Boy', '36/Cherry Boy'], ['TSUNDERE', '37/TSUNDERE'], ['Tentacle', '38/Tentacle'], ['Vomit', '39/Vomit'], ['Torture', '40/Torture'], ['10??', '41/10??'], ['Actress Best Compilation', '42/Actress Best Compilation'], ['Hot Spring', '43/Hot Spring'], ['Masochist Man', '44/Masochist Man'], ['Original Collaboration', '45/Original Collaboration'], ['More Than 16 Hours Of Footage', '46/More Than 16 Hours Of Footage'], ['Huge Dick - Large Dick', '47/Huge Dick - Large Dick'], ['????????', '48/????????'], ['??', '49/??'], ['Big Asses', '50/Big Asses'], ['????', '51/????'], ['???', '52/???'], ['??', '53/??'], ['Kiss Kiss', '54/Kiss Kiss'], ['Sweating', '55/Sweating'], ['Waitress', '56/Waitress'], ['Schoolgirl', '57/Schoolgirl'], ['Female Anchor', '58/Female Anchor'], ['Gal', '59/Gal'], ['Black Man', '60/Black Man'], ['Slut', '61/Slut'], ['Nurse', '62/Nurse'], ['Private Tutor', '63/Private Tutor'], ['MILF', '64/MILF'], ['Female Teacher', '65/Female Teacher'], ['Campaign Girl', '66/Campaign Girl'], ['College Girl', '67/College Girl'], ['Race Queen', '68/Race Queen'], ['Club Hostess & Sex Worker', '69/Club Hostess & Sex Worker'], ['Various Worker', '70/Various Worker'], ['Female Doctor', '71/Female Doctor'], ['Married Woman', '72/Married Woman'], ['Caucasian Actress', '73/Caucasian Actress'], ['Princess & Mademoiselle', '74/Princess & Mademoiselle'], ['Widow', '75/Widow'], ['Bus Tour Guide', '76/Bus Tour Guide'], ['Martial Arts', '77/Martial Arts'], ['Older Sister', '78/Older Sister'], ['Young Wife', '79/Young Wife'], ['Beautiful Girl', '80/Beautiful Girl'], ['Secretary', '81/Secretary'], ['Model', '82/Model'], ['Housewife', '83/Housewife'], ['Lookalike', '84/Lookalike'], ['Female Detective', '85/Female Detective'], ['Action & Fighting', '86/Action & Fighting'], ['Stepmom', '87/Stepmom'], ['Instructor', '88/Instructor'], ['Hostess', '89/Hostess'], ['Asian Actress', '90/Asian Actress'], ['Princess', '91/Princess'], ['Childhood Friend', '92/Childhood Friend'], ['YAKUZA', '93/YAKUZA'], ['Cosplay', '94/Cosplay'], ['Glasses', '95/Glasses'], ['Swimsuits', '96/Swimsuits'], ['School Uniform', '97/School Uniform'], ['Miniskirt', '98/Miniskirt'], ['Maid', '99/Maid'], ['Chinese Dress', '100/Chinese Dress'], ['School Swimsuits', '101/School Swimsuits'], ['Sailor Uniform', '102/Sailor Uniform'], ['Lingerie', '103/Lingerie'], ['Gym Clothes', '104/Gym Clothes'], ['KIMONO', '105/KIMONO'], ['Office Lady', '106/Office Lady'], ['Tight Dress', '107/Tight Dress'], ['Pantyhose', '108/Pantyhose'], ['Stewardess', '109/Stewardess'], ['Miniskirt Police', '110/Miniskirt Police'], ['Naked Apron', '111/Naked Apron'], ['Leotards', '112/Leotards'], ['Uniform', '113/Uniform'], ['Loose Socks', '114/Loose Socks'], ['Priestess', '115/Priestess'], ['Animal Ears', '116/Animal Ears'], ['Bunny Girl', '117/Bunny Girl'], ['Non-nude Erotica', '118/Non-nude Erotica'], ['Panty Shot', '119/Panty Shot'], ['Cross Dresser', '120/Cross Dresser'], ['Female Ninja', '121/Female Ninja'], ['Doll', '122/Doll'], ['Knee-High Socks', '123/Knee-High Socks'], ['Female Soldier', '124/Female Soldier'], ['Big Tits', '127/Big Tits'], ['Small Tits', '128/Small Tits'], ['Lolicon', '129/Lolicon'], ['Mature Woman', '130/Mature Woman'], ['Pregnant', '131/Pregnant'], ['Slender', '132/Slender'], ['Chubby', '133/Chubby'], ['Shaved Pussy', '134/Shaved Pussy'], ['Transsexual', '135/Transsexual'], ['Tall Girl', '136/Tall Girl'], ['Ass Lover', '137/Ass Lover'], ['Short & Petite', '138/Short & Petite'], ['Beautiful Tits', '139/Beautiful Tits'], ['Muscular', '140/Muscular'], ['Huge Tits', '141/Huge Tits'], ['Creampie', '142/Creampie'], ['Facial', '143/Facial'], ['Masturbation', '144/Masturbation'], ['BUKKAKE', '145/BUKKAKE'], ['Anal', '146/Anal'], ['Cum Swallowing', '147/Cum Swallowing'], ['Handjob', '148/Handjob'], ['Urination', '149/Urination'], ['Orgy', '150/Orgy'], ['Blowjob', '151/Blowjob'], ['Golden Shower', '152/Golden Shower'], ['Pooping', '153/Pooping'], ['Titty Fuck', '154/Titty Fuck'], ['Squirting', '155/Squirting'], ['Dirty Talk', '156/Dirty Talk'], ['69', '157/69'], ['Deep Throat', '158/Deep Throat'], ['Fisting', '159/Fisting'], ['Cunnilingus', '160/Cunnilingus'], ['Cowgirl', '161/Cowgirl'], ['Massage', '162/Massage'], ['Fingering', '163/Fingering'], ['Breast Milk', '164/Breast Milk'], ['Footjob', '165/Footjob'], ['Scat', '166/Scat'], ['Face Sitting', '167/Face Sitting'], ['AF', '168/AF'], ['Vibrator', '170/Vibrator'], ['Bondage', '171/Bondage'], ['Egg Vibrator', '172/Egg Vibrator'], ['Sex Toys', '173/Sex Toys'], ['Scat', '174/Scat'], ['BDSM', '175/BDSM'], ['Car Sex', '176/Car Sex'], ['Drugs', '177/Drugs'], ['Rape', '178/Rape'], ['Bondage', '179/Bondage'], ['Confinement', '180/Confinement'], ['Enema', '181/Enema'], ['Gyno Exam', '182/Gyno Exam'], ['Object Insertion', '183/Object Insertion'], ['Gang Bang', '184/Gang Bang'], ['Tied Up', '185/Tied Up'], ['Torture & Rape', '186/Torture & Rape'], ['Shame', '187/Shame'], ['Lotion', '188/Lotion'], ['Hypnotism', '189/Hypnotism'], ['G-Spot', '190/G-Spot'], ['Big Vibrator', '191/Big Vibrator'], ['Quickie', '192/Quickie'], ['Compilation', '193/Compilation'], ['Featured Actress', '194/Featured Actress'], ['DMM Exclusive', '195/DMM Exclusive'], ['Independent', '196/Independent'], ['Genital Close-Up', '197/Genital Close-Up'], ['Amateur', '198/Amateur'], ['POV', '199/POV'], ['Foreign Imports', '200/Foreign Imports'], ['Documentary', '201/Documentary'], ['Homemade', '202/Homemade'], ['Digital Mosaic', '203/Digital Mosaic'], ['Debut', '204/Debut'], ['Classics', '205/Classics'], ['Minimal Mosaic', '206/Minimal Mosaic'], ['Over 4 Hours', '207/Over 4 Hours'], ['Idol Video', '208/Idol Video'], ['POV', '209/POV'], ['Hi-Def', '210/Hi-Def'], ['Love', '211/Love'], ['Drama', '212/Drama'], ['Reprint', '213/Reprint'], ['Sale (limited time)', '214/Sale (limited time)'], ['Series', '215/Series'], ['Special Effects', '216/Special Effects'], ['3D', '217/3D'], ['Restricted to Under 18s', '219/Restricted to Under 18s'], ['R-15', '220/R-15'], ['DMM Exclusive', '221/DMM Exclusive'], ['How To', '222/How To'], ['Boys Love', '223/Boys Love'], ['Horror', '224/Horror'], ['Collaboration work', '225/Collaboration work'], ['Youthful', '226/Youthful'], ['Training', '227/Training'], ['Reluctant', '228/Reluctant'], ['Relatives', '229/Relatives'], ['Petite', '230/Petite'], ['Action &amp; Fighting', '231/Action &amp; Fighting'], ['Humiliation', '232/Humiliation'], ['Idol &amp; Celebrity', '233/Idol &amp; Celebrity'], ['Ropes &amp; Ties', '234/Ropes &amp; Ties'], ['Anal Play', '235/Anal Play'], ['Anal Sex', '236/Anal Sex'], ['Sister', '237/Sister'], ['Princess &amp; Mademoiselle', '238/Princess &amp; Mademoiselle'], ['Club Hostess &amp; Sex Worker', '239/Club Hostess &amp; Sex Worker'], ['Paradise TV', '240/Paradise TV'], ['Groping', '241/Groping'], ['Substance Use', '242/Substance Use'], ['Hard Sex', '243/Hard Sex'], ['StaffPicks01', '245/StaffPicks01'], ['Sadism', '246/Sadism'], ['Domination', '247/Domination'], ['StaffPicks05', '248/StaffPicks05'], ['Cat Cosplay', '249/Cat Cosplay'], ['StaffPicks02', '250/StaffPicks02'], ['StaffPicks04', '251/StaffPicks04'], ['Shokushu', '252/Shokushu'], ['Action', '253/Action'], ['StaffPicks06', '254/StaffPicks06'], ['Magical Girl', '255/Magical Girl'], ['Singles&#039; Day Sale', '256/Singles&039; Day Sale'], ['Suntan', '257/Suntan'], ['For Women', '258/For Women'], ['StaffPicks03', '259/StaffPicks03'], ['Dildo', '260/Dildo'], ['Collaborative Work', '261/Collaborative Work'], ['Sci-Fi', '262/Sci-Fi'], ['Video', '263/Video'], ['Pretty Boy', '264/Pretty Boy'], ['AV OPEN 2014 Super Heavy Class', '265/AV OPEN 2014 Super Heavy Class'], ['AV Open 2014 Middleweight', '266/AV Open 2014 Middleweight'], ['Live Game Filming Edition', '267/Live Game Filming Edition'], ['AV Open 2014 Heavyweight', '268/AV Open 2014 Heavyweight'], ['Super Heroine', '269/Super Heroine'], ['Premature Ejaculation', '270/Premature Ejaculation'], ['Harlem', '271/Harlem'], ['SOD Special Offer', '272/SOD Special Offer'], ['AV OPEN 2015 Variety Show Division', '273/AV OPEN 2015 Variety Show Division'], ['AV OPEN 2015 Amateur Division', '275/AV OPEN 2015 Amateur Division'], ['AV OPEN 2015 Virgin Division', '276/AV OPEN 2015 Virgin Division'], ['AV OPEN 2015 Porn Star Division', '277/AV OPEN 2015 Porn Star Division'], ['AV OPEN 2015 Cougar Division', '279/AV OPEN 2015 Cougar Division'], ['Special Smartphone Vertical Video', '280/Special Smartphone Vertical Video'], ['Anime', '281/Anime'], ['AV OPEN 2016 Porn Stars Division', '282/AV OPEN 2016 Porn Stars Division'], ['AV OPEN 2016 Hardcore Division', '283/AV OPEN 2016 Hardcore Division'], ['AV OPEN 2016 Stories &amp; Documentaries Division', '284/AV OPEN 2016 Stories &amp; Documentaries Division'], ['AV OPEN 2016 Amateurs Division', '285/AV OPEN 2016 Amateurs Division'], ['AV OPEN 2016 Lolita Babes Division', '286/AV OPEN 2016 Lolita Babes Division'], ['AV OPEN 2016 Variety Division', '287/AV OPEN 2016 Variety Division'], ['AV OPEN 2016 Extreme &amp; Fetish Division', '288/AV OPEN 2016 Extreme &amp; Fetish Division'], ['AV OPEN 2016 Planning Division', '289/AV OPEN 2016 Planning Division'], ['AV OPEN 2016 Wives &amp; Mature Women Division', '290/AV OPEN 2016 Wives &amp; Mature Women Division'], ['Bitch', '291/Bitch'], ['Gonzo', '292/Gonzo'], ['Prizes Available (AV Baseball)', '293/Prizes Available (AV Baseball)'], ['Time Warp', '294/Time Warp'], ['Comedy', '295/Comedy'], ['BL', '296/BL'], ['Fantasy', '297/Fantasy'], ['Shemale', '299/Shemale'], ['AV OPEN 2017 Actress Category', '300/AV OPEN 2017 Actress Category'], ['AV OPEN 2017 Documentary Category', '301/AV OPEN 2017 Documentary Category'], ['AV OPEN 2017 Fetish Category', '302/AV OPEN 2017 Fetish Category'], ['AV OPEN 2017 Young Girl Category', '303/AV OPEN 2017 Young Girl Category'], ['AV OPEN 2017 Mania Category', '305/AV OPEN 2017 Mania Category'], ['AV OPEN 2017 Project Category', '306/AV OPEN 2017 Project Category'], ['AV OPEN 2017 Hardcare Category', '307/AV OPEN 2017 Hardcare Category'], ['AV OPEN 2017 Amateur Category', '308/AV OPEN 2017 Amateur Category'], ['AV OPEN 2017 Drama Category', '309/AV OPEN 2017 Drama Category'], ['Confessional', '310/Confessional'], ['Set Items', '312/Set Items'], ['Horny', '313/Horny'], ['Special 8 studios 30% OFF SALE', '314/Special 8 studios 30% OFF SALE'], ['Straight-To-Video', '315/Straight-To-Video'], ['2018 Summer SALE', '316/2018 Summer SALE'], ['VR Exclusive', '317/VR Exclusive'], ['Exclusive Distribution', '318/Exclusive Distribution'], ['Romantic Comedy', '319/Romantic Comedy'], ['High-Quality VR', '320/High-Quality VR'], ['Eros company', '321/Eros company'], ['FANZA Exclusive', '322/FANZA Exclusive'], ['Winter SALE 2018', '324/Winter SALE 2018'], ['AV OPEN 2018 Actress Department', '325/AV OPEN 2018 Actress Department'], ['AV OPEN 2018 Planning Department', '326/AV OPEN 2018 Planning Department'], ['AV OPEN 2018 Amateur Department', '327/AV OPEN 2018 Amateur Department'], ['AV OPEN 2018 Fetish Department', '328/AV OPEN 2018 Fetish Department'], ['AV OPEN 2018 Hardcore Department', '330/AV OPEN 2018 Hardcore Department'], ['AV OPEN 2018 Virgin Department', '331/AV OPEN 2018 Virgin Department'], ['Serious', '332/Serious'], ['M-jo', '333/M-jo'], ['Female Boss', '334/Female Boss'], ['Soapland Girl', '335/Soapland Girl'], ['Titty Shots', '336/Titty Shots'], ['Trip', '337/Trip'], ['Candle Drippings', '338/Candle Drippings'], ['Masturbation Support', '339/Masturbation Support'], ['Swallowing', '340/Swallowing'], ['Adopted Daughter', '341/Adopted Daughter'], ['Orgasm', '343/Orgasm'], ['Mensetsu', '344/Mensetsu'], ['Otaku', '345/Otaku'], ['Receptionist', '346/Receptionist'], ['No Bra', '347/No Bra'], ['No Panties', '348/No Panties'], ['Celeb', '351/Celeb'], ['Date', '353/Date'], ['Business Suit', '354/Business Suit'], ['SAKURA SALE', '355/SAKURA SALE'], ['Abuse', '356/Abuse'], ['Doggystyle', '357/Doggystyle'], ['Couple Swapping', '358/Couple Swapping'], ['Old Man', '359/Old Man'], ['Bath', '360/Bath'], ['Mask', '361/Mask'], ['Auntie', '362/Auntie'], ['Athlete', '364/Athlete'], ['Hotel', '365/Hotel'], ['Spanking', '366/Spanking'], ['Yoga', '367/Yoga'], ['Flexible body', '369/Flexible body'], ['Nose Fuck', '370/Nose Fuck'], ['Queen', '371/Queen'], ['Cheerleader', '372/Cheerleader'], ['Eyes-Roll-Back, Fainting', '373/Eyes-Roll-Back, Fainting'], ['Old Lady', '374/Old Lady'], ['Special 10 studios SALE', '376/Special 10 studios SALE'], ['Club Manager', '377/Club Manager'], ['Special 9 studios SALE', '378/Special 9 studios SALE'], ['Summer Sale 50% OFF', '379/Summer Sale 50% OFF'], ['Emmanuel', '380/Emmanuel'], ['Daydreamers', '381/Daydreamers'], ['Mom Friends', '382/Mom Friends'], ['Special 7 studios OFF SALE', '383/Special 7 studios OFF SALE'], ['Special 5 studios SALE', '386/Special 5 studios SALE'], ['Neglect', '388/Neglect'], ['Thriller', '389/Thriller'], ['S********l', '390/S********l'], ['H*********n', '391/H*********n'], ['C***dhood Friend', '392/C***dhood Friend'], ['G*******g', '393/G*******g'], ['Stepfamily', '395/Stepfamily'], ['Embarrassment', '396/Embarrassment'], ['Old Playmates', '397/Old Playmates'], ['S**tology', '398/S**tology'], ['2019 Winter SALE', '399/2019 Winter SALE'], ['Brand Store SALE', '400/Brand Store SALE'], ['Harem', '401/Harem'], ['A***e', '402/A***e'], ['Coprophagy', '406/Coprophagy'], ['Special 7 studios SALE', '409/Special 7 studios SALE'], ['Spring festival SALE', '410/Spring festival SALE'], ['Best New Actress SALE 2', '418/Best New Actress SALE 2'], ['VR 4Th Anniversary SALE', '419/VR 4Th Anniversary SALE'], ['4K', '420/4K'], ['Fuku Bukuro', '423/Fuku Bukuro'], ['2020 Winter SALE', '424/2020 Winter SALE'], ['2020 Winter SALE 2', '425/2020 Winter SALE 2'], ['2020 Winter SALE 3', '426/2020 Winter SALE 3'], ['S1 NO.1 STYLE SALE', '429/S1 NO.1 STYLE SALE'], ['S1 NO.1 STYLE SALE 3', '431/S1 NO.1 STYLE SALE 3'], ['Summer Sale 50% OFF 2', '439/Summer Sale 50% OFF 2'], ['----', '440/----'], ['Brand Store 30% OFF SALE', '444/Brand Store 30% OFF SALE'], ['2021 Winter SALE 4', '445/2021 Winter SALE 4'], ['K M Produce 30% OFF SALE', '449/K M Produce 30% OFF SALE'], ['s***acon', '453/s***acon'], ['Panties Festival Sale', '454/Panties Festival Sale'], ['Scatology', '456/Scatology'], ['S******n', '457/S******n'], ['Academy Uniform', '459/Academy Uniform'], ['S*******y', '460/S*******y'], ['Interview', '461/Interview']]}, 'groups': []}, {'type_id': 'censored', 'type_name': '有码AV', 'subcategories': {'key': 'genre', 'name': 'Genre', 'value': [['Variety', '1/Variety'], ['Lesbian', '2/Lesbian'], ['Picking Up Girls', '3/Picking Up Girls'], ['Outdoor', '4/Outdoor'], ['Idol & Celebrity', '5/Idol & Celebrity'], ['Other Fetishes', '6/Other Fetishes'], ['Incest', '7/Incest'], ['Big Tits Lover', '8/Big Tits Lover'], ['Couple', '9/Couple'], ['Gay', '10/Gay'], ['Nymphomaniac', '11/Nymphomaniac'], ['Voyeur', '12/Voyeur'], ['Foot Fetish', '13/Foot Fetish'], ['Others', '14/Others'], ['Molester', '15/Molester'], ['Reverse Pick Up', '16/Reverse Pick Up'], ['Sex Slave', '17/Sex Slave'], ['Dance', '18/Dance'], ['Hermaphrodite', '19/Hermaphrodite'], ['Older & Younger Sister', '20/Older & Younger Sister'], ['Adultery', '21/Adultery'], ['Rough Sex', '22/Rough Sex'], ['School', '23/School'], ['Pranks', '24/Pranks'], ['Daydream', '25/Daydream'], ['Cruelty', '26/Cruelty'], ['Drunk Girl', '27/Drunk Girl'], ['Virgin', '28/Virgin'], ['Massage Parlor', '29/Massage Parlor'], ['Sexy', '30/Sexy'], ['Lesbian Kissing', '31/Lesbian Kissing'], ['Sports', '32/Sports'], ['Tickling', '33/Tickling'], ['Cheating Wife', '34/Cheating Wife'], ['Shotacon', '35/Shotacon'], ['Cherry Boy', '36/Cherry Boy'], ['TSUNDERE', '37/TSUNDERE'], ['Tentacle', '38/Tentacle'], ['Vomit', '39/Vomit'], ['Torture', '40/Torture'], ['10??', '41/10??'], ['Actress Best Compilation', '42/Actress Best Compilation'], ['Hot Spring', '43/Hot Spring'], ['Masochist Man', '44/Masochist Man'], ['Original Collaboration', '45/Original Collaboration'], ['More Than 16 Hours Of Footage', '46/More Than 16 Hours Of Footage'], ['Huge Dick - Large Dick', '47/Huge Dick - Large Dick'], ['????????', '48/????????'], ['??', '49/??'], ['Big Asses', '50/Big Asses'], ['????', '51/????'], ['???', '52/???'], ['??', '53/??'], ['Kiss Kiss', '54/Kiss Kiss'], ['Sweating', '55/Sweating'], ['Waitress', '56/Waitress'], ['Schoolgirl', '57/Schoolgirl'], ['Female Anchor', '58/Female Anchor'], ['Gal', '59/Gal'], ['Black Man', '60/Black Man'], ['Slut', '61/Slut'], ['Nurse', '62/Nurse'], ['Private Tutor', '63/Private Tutor'], ['MILF', '64/MILF'], ['Female Teacher', '65/Female Teacher'], ['Campaign Girl', '66/Campaign Girl'], ['College Girl', '67/College Girl'], ['Race Queen', '68/Race Queen'], ['Club Hostess & Sex Worker', '69/Club Hostess & Sex Worker'], ['Various Worker', '70/Various Worker'], ['Female Doctor', '71/Female Doctor'], ['Married Woman', '72/Married Woman'], ['Caucasian Actress', '73/Caucasian Actress'], ['Princess & Mademoiselle', '74/Princess & Mademoiselle'], ['Widow', '75/Widow'], ['Bus Tour Guide', '76/Bus Tour Guide'], ['Martial Arts', '77/Martial Arts'], ['Older Sister', '78/Older Sister'], ['Young Wife', '79/Young Wife'], ['Beautiful Girl', '80/Beautiful Girl'], ['Secretary', '81/Secretary'], ['Model', '82/Model'], ['Housewife', '83/Housewife'], ['Lookalike', '84/Lookalike'], ['Female Detective', '85/Female Detective'], ['Action & Fighting', '86/Action & Fighting'], ['Stepmom', '87/Stepmom'], ['Instructor', '88/Instructor'], ['Hostess', '89/Hostess'], ['Asian Actress', '90/Asian Actress'], ['Princess', '91/Princess'], ['Childhood Friend', '92/Childhood Friend'], ['YAKUZA', '93/YAKUZA'], ['Cosplay', '94/Cosplay'], ['Glasses', '95/Glasses'], ['Swimsuits', '96/Swimsuits'], ['School Uniform', '97/School Uniform'], ['Miniskirt', '98/Miniskirt'], ['Maid', '99/Maid'], ['Chinese Dress', '100/Chinese Dress'], ['School Swimsuits', '101/School Swimsuits'], ['Sailor Uniform', '102/Sailor Uniform'], ['Lingerie', '103/Lingerie'], ['Gym Clothes', '104/Gym Clothes'], ['KIMONO', '105/KIMONO'], ['Office Lady', '106/Office Lady'], ['Tight Dress', '107/Tight Dress'], ['Pantyhose', '108/Pantyhose'], ['Stewardess', '109/Stewardess'], ['Miniskirt Police', '110/Miniskirt Police'], ['Naked Apron', '111/Naked Apron'], ['Leotards', '112/Leotards'], ['Uniform', '113/Uniform'], ['Loose Socks', '114/Loose Socks'], ['Priestess', '115/Priestess'], ['Animal Ears', '116/Animal Ears'], ['Bunny Girl', '117/Bunny Girl'], ['Non-nude Erotica', '118/Non-nude Erotica'], ['Panty Shot', '119/Panty Shot'], ['Cross Dresser', '120/Cross Dresser'], ['Female Ninja', '121/Female Ninja'], ['Doll', '122/Doll'], ['Knee-High Socks', '123/Knee-High Socks'], ['Female Soldier', '124/Female Soldier'], ['Big Tits', '127/Big Tits'], ['Small Tits', '128/Small Tits'], ['Lolicon', '129/Lolicon'], ['Mature Woman', '130/Mature Woman'], ['Pregnant', '131/Pregnant'], ['Slender', '132/Slender'], ['Chubby', '133/Chubby'], ['Shaved Pussy', '134/Shaved Pussy'], ['Transsexual', '135/Transsexual'], ['Tall Girl', '136/Tall Girl'], ['Ass Lover', '137/Ass Lover'], ['Short & Petite', '138/Short & Petite'], ['Beautiful Tits', '139/Beautiful Tits'], ['Muscular', '140/Muscular'], ['Huge Tits', '141/Huge Tits'], ['Creampie', '142/Creampie'], ['Facial', '143/Facial'], ['Masturbation', '144/Masturbation'], ['BUKKAKE', '145/BUKKAKE'], ['Anal', '146/Anal'], ['Cum Swallowing', '147/Cum Swallowing'], ['Handjob', '148/Handjob'], ['Urination', '149/Urination'], ['Orgy', '150/Orgy'], ['Blowjob', '151/Blowjob'], ['Golden Shower', '152/Golden Shower'], ['Pooping', '153/Pooping'], ['Titty Fuck', '154/Titty Fuck'], ['Squirting', '155/Squirting'], ['Dirty Talk', '156/Dirty Talk'], ['69', '157/69'], ['Deep Throat', '158/Deep Throat'], ['Fisting', '159/Fisting'], ['Cunnilingus', '160/Cunnilingus'], ['Cowgirl', '161/Cowgirl'], ['Massage', '162/Massage'], ['Fingering', '163/Fingering'], ['Breast Milk', '164/Breast Milk'], ['Footjob', '165/Footjob'], ['Scat', '166/Scat'], ['Face Sitting', '167/Face Sitting'], ['AF', '168/AF'], ['Vibrator', '170/Vibrator'], ['Bondage', '171/Bondage'], ['Egg Vibrator', '172/Egg Vibrator'], ['Sex Toys', '173/Sex Toys'], ['Scat', '174/Scat'], ['BDSM', '175/BDSM'], ['Car Sex', '176/Car Sex'], ['Drugs', '177/Drugs'], ['Rape', '178/Rape'], ['Bondage', '179/Bondage'], ['Confinement', '180/Confinement'], ['Enema', '181/Enema'], ['Gyno Exam', '182/Gyno Exam'], ['Object Insertion', '183/Object Insertion'], ['Gang Bang', '184/Gang Bang'], ['Tied Up', '185/Tied Up'], ['Torture & Rape', '186/Torture & Rape'], ['Shame', '187/Shame'], ['Lotion', '188/Lotion'], ['Hypnotism', '189/Hypnotism'], ['G-Spot', '190/G-Spot'], ['Big Vibrator', '191/Big Vibrator'], ['Quickie', '192/Quickie'], ['Compilation', '193/Compilation'], ['Featured Actress', '194/Featured Actress'], ['DMM Exclusive', '195/DMM Exclusive'], ['Independent', '196/Independent'], ['Genital Close-Up', '197/Genital Close-Up'], ['Amateur', '198/Amateur'], ['POV', '199/POV'], ['Foreign Imports', '200/Foreign Imports'], ['Documentary', '201/Documentary'], ['Homemade', '202/Homemade'], ['Digital Mosaic', '203/Digital Mosaic'], ['Debut', '204/Debut'], ['Classics', '205/Classics'], ['Minimal Mosaic', '206/Minimal Mosaic'], ['Over 4 Hours', '207/Over 4 Hours'], ['Idol Video', '208/Idol Video'], ['POV', '209/POV'], ['Hi-Def', '210/Hi-Def'], ['Love', '211/Love'], ['Drama', '212/Drama'], ['Reprint', '213/Reprint'], ['Sale (limited time)', '214/Sale (limited time)'], ['Series', '215/Series'], ['Special Effects', '216/Special Effects'], ['3D', '217/3D'], ['Restricted to Under 18s', '219/Restricted to Under 18s'], ['R-15', '220/R-15'], ['DMM Exclusive', '221/DMM Exclusive'], ['How To', '222/How To'], ['Boys Love', '223/Boys Love'], ['Horror', '224/Horror'], ['Collaboration work', '225/Collaboration work'], ['Youthful', '226/Youthful'], ['Training', '227/Training'], ['Reluctant', '228/Reluctant'], ['Relatives', '229/Relatives'], ['Petite', '230/Petite'], ['Action &amp; Fighting', '231/Action &amp; Fighting'], ['Humiliation', '232/Humiliation'], ['Idol &amp; Celebrity', '233/Idol &amp; Celebrity'], ['Ropes &amp; Ties', '234/Ropes &amp; Ties'], ['Anal Play', '235/Anal Play'], ['Anal Sex', '236/Anal Sex'], ['Sister', '237/Sister'], ['Princess &amp; Mademoiselle', '238/Princess &amp; Mademoiselle'], ['Club Hostess &amp; Sex Worker', '239/Club Hostess &amp; Sex Worker'], ['Paradise TV', '240/Paradise TV'], ['Groping', '241/Groping'], ['Substance Use', '242/Substance Use'], ['Hard Sex', '243/Hard Sex'], ['StaffPicks01', '245/StaffPicks01'], ['Sadism', '246/Sadism'], ['Domination', '247/Domination'], ['StaffPicks05', '248/StaffPicks05'], ['Cat Cosplay', '249/Cat Cosplay'], ['StaffPicks02', '250/StaffPicks02'], ['StaffPicks04', '251/StaffPicks04'], ['Shokushu', '252/Shokushu'], ['Action', '253/Action'], ['StaffPicks06', '254/StaffPicks06'], ['Magical Girl', '255/Magical Girl'], ['Singles&#039; Day Sale', '256/Singles&039; Day Sale'], ['Suntan', '257/Suntan'], ['For Women', '258/For Women'], ['StaffPicks03', '259/StaffPicks03'], ['Dildo', '260/Dildo'], ['Collaborative Work', '261/Collaborative Work'], ['Sci-Fi', '262/Sci-Fi'], ['Video', '263/Video'], ['Pretty Boy', '264/Pretty Boy'], ['AV OPEN 2014 Super Heavy Class', '265/AV OPEN 2014 Super Heavy Class'], ['AV Open 2014 Middleweight', '266/AV Open 2014 Middleweight'], ['Live Game Filming Edition', '267/Live Game Filming Edition'], ['AV Open 2014 Heavyweight', '268/AV Open 2014 Heavyweight'], ['Super Heroine', '269/Super Heroine'], ['Premature Ejaculation', '270/Premature Ejaculation'], ['Harlem', '271/Harlem'], ['SOD Special Offer', '272/SOD Special Offer'], ['AV OPEN 2015 Variety Show Division', '273/AV OPEN 2015 Variety Show Division'], ['AV OPEN 2015 Amateur Division', '275/AV OPEN 2015 Amateur Division'], ['AV OPEN 2015 Virgin Division', '276/AV OPEN 2015 Virgin Division'], ['AV OPEN 2015 Porn Star Division', '277/AV OPEN 2015 Porn Star Division'], ['AV OPEN 2015 Cougar Division', '279/AV OPEN 2015 Cougar Division'], ['Special Smartphone Vertical Video', '280/Special Smartphone Vertical Video'], ['Anime', '281/Anime'], ['AV OPEN 2016 Porn Stars Division', '282/AV OPEN 2016 Porn Stars Division'], ['AV OPEN 2016 Hardcore Division', '283/AV OPEN 2016 Hardcore Division'], ['AV OPEN 2016 Stories &amp; Documentaries Division', '284/AV OPEN 2016 Stories &amp; Documentaries Division'], ['AV OPEN 2016 Amateurs Division', '285/AV OPEN 2016 Amateurs Division'], ['AV OPEN 2016 Lolita Babes Division', '286/AV OPEN 2016 Lolita Babes Division'], ['AV OPEN 2016 Variety Division', '287/AV OPEN 2016 Variety Division'], ['AV OPEN 2016 Extreme &amp; Fetish Division', '288/AV OPEN 2016 Extreme &amp; Fetish Division'], ['AV OPEN 2016 Planning Division', '289/AV OPEN 2016 Planning Division'], ['AV OPEN 2016 Wives &amp; Mature Women Division', '290/AV OPEN 2016 Wives &amp; Mature Women Division'], ['Bitch', '291/Bitch'], ['Gonzo', '292/Gonzo'], ['Prizes Available (AV Baseball)', '293/Prizes Available (AV Baseball)'], ['Time Warp', '294/Time Warp'], ['Comedy', '295/Comedy'], ['BL', '296/BL'], ['Fantasy', '297/Fantasy'], ['Shemale', '299/Shemale'], ['AV OPEN 2017 Actress Category', '300/AV OPEN 2017 Actress Category'], ['AV OPEN 2017 Documentary Category', '301/AV OPEN 2017 Documentary Category'], ['AV OPEN 2017 Fetish Category', '302/AV OPEN 2017 Fetish Category'], ['AV OPEN 2017 Young Girl Category', '303/AV OPEN 2017 Young Girl Category'], ['AV OPEN 2017 Mania Category', '305/AV OPEN 2017 Mania Category'], ['AV OPEN 2017 Project Category', '306/AV OPEN 2017 Project Category'], ['AV OPEN 2017 Hardcare Category', '307/AV OPEN 2017 Hardcare Category'], ['AV OPEN 2017 Amateur Category', '308/AV OPEN 2017 Amateur Category'], ['AV OPEN 2017 Drama Category', '309/AV OPEN 2017 Drama Category'], ['Confessional', '310/Confessional'], ['Set Items', '312/Set Items'], ['Horny', '313/Horny'], ['Special 8 studios 30% OFF SALE', '314/Special 8 studios 30% OFF SALE'], ['Straight-To-Video', '315/Straight-To-Video'], ['2018 Summer SALE', '316/2018 Summer SALE'], ['VR Exclusive', '317/VR Exclusive'], ['Exclusive Distribution', '318/Exclusive Distribution'], ['Romantic Comedy', '319/Romantic Comedy'], ['High-Quality VR', '320/High-Quality VR'], ['Eros company', '321/Eros company'], ['FANZA Exclusive', '322/FANZA Exclusive'], ['Winter SALE 2018', '324/Winter SALE 2018'], ['AV OPEN 2018 Actress Department', '325/AV OPEN 2018 Actress Department'], ['AV OPEN 2018 Planning Department', '326/AV OPEN 2018 Planning Department'], ['AV OPEN 2018 Amateur Department', '327/AV OPEN 2018 Amateur Department'], ['AV OPEN 2018 Fetish Department', '328/AV OPEN 2018 Fetish Department'], ['AV OPEN 2018 Hardcore Department', '330/AV OPEN 2018 Hardcore Department'], ['AV OPEN 2018 Virgin Department', '331/AV OPEN 2018 Virgin Department'], ['Serious', '332/Serious'], ['M-jo', '333/M-jo'], ['Female Boss', '334/Female Boss'], ['Soapland Girl', '335/Soapland Girl'], ['Titty Shots', '336/Titty Shots'], ['Trip', '337/Trip'], ['Candle Drippings', '338/Candle Drippings'], ['Masturbation Support', '339/Masturbation Support'], ['Swallowing', '340/Swallowing'], ['Adopted Daughter', '341/Adopted Daughter'], ['Orgasm', '343/Orgasm'], ['Mensetsu', '344/Mensetsu'], ['Otaku', '345/Otaku'], ['Receptionist', '346/Receptionist'], ['No Bra', '347/No Bra'], ['No Panties', '348/No Panties'], ['Celeb', '351/Celeb'], ['Date', '353/Date'], ['Business Suit', '354/Business Suit'], ['SAKURA SALE', '355/SAKURA SALE'], ['Abuse', '356/Abuse'], ['Doggystyle', '357/Doggystyle'], ['Couple Swapping', '358/Couple Swapping'], ['Old Man', '359/Old Man'], ['Bath', '360/Bath'], ['Mask', '361/Mask'], ['Auntie', '362/Auntie'], ['Athlete', '364/Athlete'], ['Hotel', '365/Hotel'], ['Spanking', '366/Spanking'], ['Yoga', '367/Yoga'], ['Flexible body', '369/Flexible body'], ['Nose Fuck', '370/Nose Fuck'], ['Queen', '371/Queen'], ['Cheerleader', '372/Cheerleader'], ['Eyes-Roll-Back, Fainting', '373/Eyes-Roll-Back, Fainting'], ['Old Lady', '374/Old Lady'], ['Special 10 studios SALE', '376/Special 10 studios SALE'], ['Club Manager', '377/Club Manager'], ['Special 9 studios SALE', '378/Special 9 studios SALE'], ['Summer Sale 50% OFF', '379/Summer Sale 50% OFF'], ['Emmanuel', '380/Emmanuel'], ['Daydreamers', '381/Daydreamers'], ['Mom Friends', '382/Mom Friends'], ['Special 7 studios OFF SALE', '383/Special 7 studios OFF SALE'], ['Special 5 studios SALE', '386/Special 5 studios SALE'], ['Neglect', '388/Neglect'], ['Thriller', '389/Thriller'], ['S********l', '390/S********l'], ['H*********n', '391/H*********n'], ['C***dhood Friend', '392/C***dhood Friend'], ['G*******g', '393/G*******g'], ['Stepfamily', '395/Stepfamily'], ['Embarrassment', '396/Embarrassment'], ['Old Playmates', '397/Old Playmates'], ['S**tology', '398/S**tology'], ['2019 Winter SALE', '399/2019 Winter SALE'], ['Brand Store SALE', '400/Brand Store SALE'], ['Harem', '401/Harem'], ['A***e', '402/A***e'], ['Coprophagy', '406/Coprophagy'], ['Special 7 studios SALE', '409/Special 7 studios SALE'], ['Spring festival SALE', '410/Spring festival SALE'], ['Best New Actress SALE 2', '418/Best New Actress SALE 2'], ['VR 4Th Anniversary SALE', '419/VR 4Th Anniversary SALE'], ['4K', '420/4K'], ['Fuku Bukuro', '423/Fuku Bukuro'], ['2020 Winter SALE', '424/2020 Winter SALE'], ['2020 Winter SALE 2', '425/2020 Winter SALE 2'], ['2020 Winter SALE 3', '426/2020 Winter SALE 3'], ['S1 NO.1 STYLE SALE', '429/S1 NO.1 STYLE SALE'], ['S1 NO.1 STYLE SALE 3', '431/S1 NO.1 STYLE SALE 3'], ['Summer Sale 50% OFF 2', '439/Summer Sale 50% OFF 2'], ['----', '440/----'], ['Brand Store 30% OFF SALE', '444/Brand Store 30% OFF SALE'], ['2021 Winter SALE 4', '445/2021 Winter SALE 4'], ['K M Produce 30% OFF SALE', '449/K M Produce 30% OFF SALE'], ['s***acon', '453/s***acon'], ['Panties Festival Sale', '454/Panties Festival Sale'], ['Scatology', '456/Scatology'], ['S******n', '457/S******n'], ['Academy Uniform', '459/Academy Uniform'], ['S*******y', '460/S*******y'], ['Interview', '461/Interview']]}, 'groups': []}, {'type_id': 'news', 'type_name': '每日更新', 'subcategories': None, 'groups': []}, {'type_id': 'uncensored', 'type_name': '无码AV', 'subcategories': {'key': 'maker', 'name': 'Maker', 'value': [['一本道(1pondo)', '32/一本道(1pondo)'], ['カリビアンコム(Caribbeancom)', '30/カリビアンコム(Caribbeancom)'], ['カリビアンコム PPV(Caribbeancompr)', '40/カリビアンコムPPV(Caribbeancompr)'], ['天然むすめ(10musume)', '31/天然むすめ(10musume)'], ['HEYZO', '17/HEYZO'], ['東京熱(Tokyo Hot)', '29/東京熱(Tokyo Hot)'], ['ガチん娘！(Gachinco)', '35/ガチん娘！(Gachinco)'], ['パコパコママ(pacopacomama)', '36/パコパコママ(pacopacomama)'], ['エッチな4610', '34/エッチな4610'], ['人妻斬り0930', '38/人妻斬り0930'], ['エッチな0930', '39/エッチな0930'], ['トリプルエックス (XXX-AV)', '126/トリプルエックス (XXX-AV)']]}, 'groups': [{'key': 'genre', 'name': 'Genre', 'value': [['Uncensored', '1/Uncensored'], ['Small Tits', '2/Small Tits'], ['Amateur', '3/Amateur'], ['Girls on Top', '4/Girls on Top'], ['Strong Doggy Style', '5/Strong Doggy Style'], ['Huge Vibrator', '6/Huge Vibrator'], ['Beautiful Skin', '7/Beautiful Skin'], ['Sample Movie', '8/Sample Movie'], ['Pretty Face', '9/Pretty Face'], ['Nice Ass', '11/Nice Ass'], ['Busty', '12/Busty'], ['Shower, Bathing', '13/Shower, Bathing'], ['Grind Girls on Top', '14/Grind Girls on Top'], ['69', '15/69'], ['Beautiful Face', '16/Beautiful Face'], ['Model', '18/Model'], ['Madam', '19/Madam'], ['Beautiful Pussy', '20/Beautiful Pussy'], ['Nice Tits', '21/Nice Tits'], ['Vacuum Oral Sex', '22/Vacuum Oral Sex'], ['Iramatio', '23/Iramatio'], ['Interviews', '24/Interviews'], ['Sexy Sis', '25/Sexy Sis'], ['Sexy Leg', '26/Sexy Leg'], ['Mature Women', '27/Mature Women'], ['Drama', '28/Drama'], ['Cream Pie', '29/Cream Pie'], ['Lingerie', '31/Lingerie'], ['saliva', '34/saliva'], ['Shiofuki', '35/Shiofuki'], ['screaming', '36/screaming'], ['Asian Hardcore', '37/Asian Hardcore'], ['Oral Cum Shots', '38/Oral Cum Shots'], ['Facial Cumshot', '39/Facial Cumshot'], ['Net tights', '40/Net tights'], ['Famous Names', '41/Famous Names'], ['Standing Doggy Style', '42/Standing Doggy Style'], ['Masturbation', '43/Masturbation'], ['UPTO 60%OFF Weekly Sale', '44/UPTO 60%OFF Weekly Sale'], ['UP TO 60%OFF Weekly Sale - January 12 - January 19', '45/UP TO 60%OFF Weekly Sale - January 12 - January 19'], ['licking Balls', '46/licking Balls'], ['Japanese Traditional Bind', '47/Japanese Traditional Bind'], ['Wives', '48/Wives'], ['Super Celeb Model', '50/Super Celeb Model'], ['Rich Girl', '51/Rich Girl'], ['Weekly Ranking Top 1', '52/Weekly Ranking Top 1'], ['Tits Job', '53/Tits Job'], ['Soapland', '54/Soapland'], ['Lotion', '55/Lotion'], ['Blu-ray Disc', '57/Blu-ray Disc'], ['Cramps', '58/Cramps'], ['Nurse', '59/Nurse'], ['Apron', '61/Apron'], ['Office Lady', '62/Office Lady'], ['Bikini, Swimsuit', '63/Bikini, Swimsuit'], ['Extreme Ero Women', '64/Extreme Ero Women'], ['POV', '65/POV'], ['Double Penetration', '66/Double Penetration'], ['Anal', '67/Anal'], ['Sitting on face', '69/Sitting on face'], ['Mini Skirt', '70/Mini Skirt'], ['Verbal Seduction', '71/Verbal Seduction'], ['Handjob', '72/Handjob'], ['Flexible Body', '73/Flexible Body'], ['Kawaii Voice', '74/Kawaii Voice'], ['Mixed Race', '75/Mixed Race'], ['Slim, Slender', '76/Slim, Slender'], ['Kawaii', '77/Kawaii'], ['Footjob', '78/Footjob'], ['Student Uniform', '79/Student Uniform'], ['Carriage', '80/Carriage'], ['Shaved Pussy', '81/Shaved Pussy'], ['Outdoor', '82/Outdoor'], ['Tanned Skin', '83/Tanned Skin'], ['Gal', '84/Gal'], ['Cabaret Club Girl', '85/Cabaret Club Girl'], ['Shemale', '86/Shemale'], ['Bondage', '87/Bondage'], ['Jeans Girl', '88/Jeans Girl'], ['Decoded', '89/Decoded'], ['Bush Cum Shot', '90/Bush Cum Shot'], ['Kimono', '91/Kimono'], ['Maid', '92/Maid'], ['Costume Play', '93/Costume Play'], ['Eye Bandage', '94/Eye Bandage'], ['Handcuffs', '95/Handcuffs'], ['3D Blu-ray', '96/3D Blu-ray'], ['Wet Clothing', '97/Wet Clothing'], ['Leotard', '98/Leotard'], ['Glasses', '99/Glasses'], ['Kinshin-Soukan', '100/Kinshin-Soukan'], ['Chat Girl', '101/Chat Girl'], ['Western Girls VS Japanese Men', '102/Western Girls VS Japanese Men'], ['Sporting Wear', '104/Sporting Wear'], ['Short Hair', '105/Short Hair'], ['Gags', '106/Gags'], ['Remote Vibrator', '107/Remote Vibrator'], ['Virtual Sex', '108/Virtual Sex'], ['Drank Sex', '109/Drank Sex'], ['Dance', '110/Dance'], ['Buruma', '112/Buruma'], ['Get girls on Street', '113/Get girls on Street'], ['Pajama, Negligee', '114/Pajama, Negligee'], ['Weekly Ranking Top1 for 3 weeks', '115/Weekly Ranking Top1 for 3 weeks'], ['Weekly Ranking Top1 for 2 weeks', '116/Weekly Ranking Top1 for 2 weeks'], ['Bunny Girl', '117/Bunny Girl'], ['fetter', '118/fetter'], ['Handy Camera', '119/Handy Camera'], ['Lunch Box Fuck', '121/Lunch Box Fuck'], ['Tall Girl', '122/Tall Girl'], ['Socks on Naked Body', '123/Socks on Naked Body'], ['All Sex', '124/All Sex'], ['Gay', '125/Gay'], ['Gay - New Releases', '127/Gay - New Releases'], ['Sample Movies', '128/Sample Movies'], ['Heal', '129/Heal'], ['Curly Hair', '130/Curly Hair'], ['Pervert on Train', '131/Pervert on Train'], ['Santa Claus', '132/Santa Claus'], ['Foods on Body', '133/Foods on Body'], ['Bristle', '134/Bristle'], ['Nose hook', '135/Nose hook'], ['Double Blowjob', '136/Double Blowjob'], ['Solo', '137/Solo'], ['Masturbate', '138/Masturbate'], ['Stroker', '139/Stroker'], ['Ugly Betty', '140/Ugly Betty'], ['Tatoo', '141/Tatoo'], ['Crying', '142/Crying'], ['Blazer', '143/Blazer'], ['In Front of ...', '144/In Front of ...'], ['Night Crawling', '145/Night Crawling'], ['Butts Cum Shot', '146/Butts Cum Shot'], ['Weekly Ranking Top1 for 4 weeks', '147/Weekly Ranking Top1 for 4 weeks'], ['Cusco', '148/Cusco'], ['Stewardess', '149/Stewardess'], ['Foreign', '150/Foreign'], ['Bror vs Japanese Chicks', '151/Bror vs Japanese Chicks'], ['choker', '152/choker'], ['Weekly Ranking Top1 for 5 weeks', '153/Weekly Ranking Top1 for 5 weeks'], ['Young', '154/Young'], ['All Anime DVDs', '156/All Anime DVDs'], ['Critical Mass', '157/Critical Mass'], ['New Arrivals', '159/New Arrivals'], ['Karaoke room', '160/Karaoke room'], ['School', '161/School'], ['Student', '162/Student'], ['Adult Source Media', '164/Adult Source Media'], ['Anchor Woman', '165/Anchor Woman'], ['Chearleaders', '166/Chearleaders'], ['Call Girl', '167/Call Girl'], ['Mix Race', '168/Mix Race'], ['Weekly Ranking Top1 for 6 weeks', '169/Weekly Ranking Top1 for 6 weeks'], ['Weekly Ranking Top1 for 7 weeks', '170/Weekly Ranking Top1 for 7 weeks'], ['Weekly Ranking Top1 for 8 weeks', '171/Weekly Ranking Top1 for 8 weeks'], ['Immediate Fcuk', '174/Immediate Fcuk'], ['Wedding Dress', '175/Wedding Dress'], ['Hairy Pussy', '176/Hairy Pussy'], ['Fetish', '177/Fetish'], ['Creampie', '178/Creampie'], ['Under water', '179/Under water'], ['Private Teacher', '180/Private Teacher'], ['China Dress', '182/China Dress'], ['Spanking', '183/Spanking'], ['Russian Girl', '184/Russian Girl'], ['3 Some', '185/3 Some'], ['Penis Band', '187/Penis Band'], ['Racing Queen', '188/Racing Queen'], ['Menstruate', '189/Menstruate'], ['Fucking holding Camera', '190/Fucking holding Camera'], ['Chubby, Fat', '191/Chubby, Fat'], ['New Release', '192/New Release'], ['Gokkun', '193/Gokkun'], ['Aggressive', '195/Aggressive'], ['Box Combo Set', '196/Box Combo Set'], ['Sex Monster', '197/Sex Monster'], ['Pre-Release', '198/Pre-Release'], ['Bukkake', '199/Bukkake'], ['Piss', '200/Piss'], ['Gangbang', '201/Gangbang'], ['Toys', '202/Toys'], ['speculum', '203/speculum'], ['splash pussy', '204/splash pussy'], ['Pussy Bukkake', '205/Pussy Bukkake'], ['Fingering', '206/Fingering'], ['clinic', '207/clinic'], ['Semen poured', '208/Semen poured'], ['Drinking Semen', '209/Drinking Semen'], ['Vibration Machine', '210/Vibration Machine'], ['Blindfold', '211/Blindfold'], ['Facesitting girl', '212/Facesitting girl'], ['Bukkomi', '213/Bukkomi'], ['Creampie-riding', '214/Creampie-riding'], ['Creampie-doggy', '215/Creampie-doggy'], ['Elmassager shaking creampie', '216/Elmassager shaking creampie'], ['Outdoors', '217/Outdoors'], ['mouth ejaculation', '218/mouth ejaculation'], ['Restroom', '219/Restroom'], ['tearing pantyhose', '220/tearing pantyhose'], ['Anal Sex', '221/Anal Sex'], ['with a black man', '222/with a black man'], ['Piledriver T.C. semen', '223/Piledriver T.C. semen'], ['Japanese-style room', '224/Japanese-style room'], ['Cleaning fellatio', '225/Cleaning fellatio'], ['announcer', '227/announcer'], ['Car', '228/Car'], ['Strap', '229/Strap'], ['shaved', '230/shaved'], ['Period', '231/Period'], ['two cocks in one pussy', '232/two cocks in one pussy'], ['Anal Creampie', '233/Anal Creampie'], ['two-hole insertion', '234/two-hole insertion'], ['Basement', '235/Basement'], ['irrumatio(irrumation)', '236/irrumatio(irrumation)'], ['love-spanking', '237/love-spanking'], ['Anal toying', '238/Anal toying'], ['collar(BDSM)', '239/collar(BDSM)'], ['Tool for opening mouse', '240/Tool for opening mouse'], ['Dharma doll', '241/Dharma doll'], ['Anal stimulation splash', '242/Anal stimulation splash'], ['Peeping Pussy', '243/Peeping Pussy'], ['Mixed juice jet', '244/Mixed juice jet'], ['semen body painting', '245/semen body painting'], ['Vaginal cave', '246/Vaginal cave'], ['Sperm licking man', '247/Sperm licking man'], ['Hand Job', '248/Hand Job'], ['speaking erotic word', '249/speaking erotic word'], ['Gas from pussy', '250/Gas from pussy'], ['office', '251/office'], ['Hung ceiling', '252/Hung ceiling'], ['Licking women anal', '253/Licking women anal'], ['Sperm shooting inside by Funnel', '254/Sperm shooting inside by Funnel'], ['cum on hair', '255/cum on hair'], ['Cum On Skirt', '256/Cum On Skirt'], ['Cum on Clothes', '257/Cum on Clothes'], ['masterbation', '258/masterbation'], ['School classroom', '259/School classroom'], ['Much bukkake', '260/Much bukkake'], ['pissing on', '261/pissing on'], ['More than 20 creampies', '262/More than 20 creampies'], ['Massive Splash', '263/Massive Splash'], ['Toilet stool headpiece', '264/Toilet stool headpiece'], ['mixed Gangbang', '265/mixed Gangbang'], ['semen food', '266/semen food'], ['creampie-duck neck', '267/creampie-duck neck'], ['Intravaginal camera', '268/Intravaginal camera'], ['Anal virgin', '269/Anal virgin'], ['Lust woman', '270/Lust woman'], ['A woman is angry', '271/A woman is angry'], ['ignoring entreaty', '272/ignoring entreaty'], ['Titty fuck', '273/Titty fuck'], ['Monitor', '274/Monitor'], ['licking foot of the man', '275/licking foot of the man'], ['Oral cum', '276/Oral cum'], ['Electric drill', '277/Electric drill'], ['Licking the anus of the man', '278/Licking the anus of the man'], ['Ugly man', '280/Ugly man'], ['refilling pussy by bukkeke semen', '281/refilling pussy by bukkeke semen'], ['Porch', '282/Porch'], ['She wants a creampie', '283/She wants a creampie'], ['sperm shorts', '284/sperm shorts'], ['massive cum discharge', '285/massive cum discharge'], ['Facesitting man', '286/Facesitting man'], ['A woman curses a man', '287/A woman curses a man'], ['heeljob(penis )', '288/heeljob(penis )'], ['air sperm discharge', '289/air sperm discharge'], ['Cum On tits', '290/Cum On tits'], ['Haircut of pubic hairs', '291/Haircut of pubic hairs'], ['Fist Fuck', '292/Fist Fuck'], ['licking semen', '293/licking semen'], ['Semen pouring Anal', '294/Semen pouring Anal'], ['Lapping', '295/Lapping'], ['Mask man', '296/Mask man'], ['tears', '297/tears'], ['Orificium vaginae Expansion', '298/Orificium vaginae Expansion'], ['Tampon', '299/Tampon'], ['Musical instrument', '300/Musical instrument'], ['Prevention of semen countercurrent', '301/Prevention of semen countercurrent'], ['Swoon white of eyes', '302/Swoon white of eyes'], ['Puke', '303/Puke'], ['creampie eating', '304/creampie eating'], ['gas', '305/gas'], ['packing play', '306/packing play'], ['licking the ear of the woman', '307/licking the ear of the woman'], ['first creampie', '308/first creampie'], ['speculum Ejaculation', '309/speculum Ejaculation'], ['pregnancy inspection', '310/pregnancy inspection'], ['Scribble on a body', '311/Scribble on a body'], ['air Piledriver splash', '312/air Piledriver splash'], ['Intestinal juice', '313/Intestinal juice'], ['drinking piss', '314/drinking piss'], ['cum on hip', '315/cum on hip'], ['sperm shooting camera', '316/sperm shooting camera'], ['Cum On Feet or leg', '317/Cum On Feet or leg'], ['Married woman', '318/Married woman'], ['Massive mouth cum', '319/Massive mouth cum'], ['drill shaking cream pie', '320/drill shaking cream pie'], ['cum on Thigh', '321/cum on Thigh'], ['food in pussy', '322/food in pussy'], ['Convulsions of the pussy', '323/Convulsions of the pussy'], ['Cum on belly', '324/Cum on belly'], ['rare pussy(Vagina)', '325/rare pussy(Vagina)'], ['bidet', '326/bidet'], ['injecting sperm to anus', '327/injecting sperm to anus'], ['cum on hand', '328/cum on hand'], ['Hands advance urination', '329/Hands advance urination'], ['let a man masturbate', '330/let a man masturbate'], ['Bath Room', '331/Bath Room'], ['More than 50 creampies', '332/More than 50 creampies'], ['Lesbian', '333/Lesbian'], ['Dildo riding', '334/Dildo riding'], ['Vault', '335/Vault'], ['Two actresses', '336/Two actresses'], ['nyotaimori', '337/nyotaimori'], ['Cum on Back Side', '338/Cum on Back Side'], ['creampie news', '339/creampie news'], ['semen hair conditioner', '340/semen hair conditioner'], ['Countercurrent sperm conditioner', '341/Countercurrent sperm conditioner'], ['Nagashi semen', '342/Nagashi semen'], ['semen bowl', '343/semen bowl'], ['Bar cabaret club', '344/Bar cabaret club'], ['candle', '345/candle'], ['water play', '346/water play'], ['Shit', '347/Shit'], ['Cum in condorm', '348/Cum in condorm'], ['pussy print', '349/pussy print'], ['Shave', '350/Shave'], ['playing urethra', '351/playing urethra'], ['Massage parlor play', '352/Massage parlor play'], ['巨乳', '353/巨乳'], ['テコキ', '354/テコキ'], ['Blow Job', '355/Blow Job'], ['妹', '356/妹'], ['飲ザーメン', '357/飲ザーメン'], ['淫乱、ハード系', '358/淫乱、ハード系'], ['騎乗位', '359/騎乗位'], ['素人', '360/素人'], ['ブッカケ', '361/ブッカケ'], ['コスプレ', '362/コスプレ'], ['人妻', '363/人妻'], ['セクシー', '364/セクシー'], ['局部アップ', '365/局部アップ'], ['カップル', '366/カップル'], ['露出', '367/露出'], ['パンチラ', '368/パンチラ'], ['拘束具', '369/拘束具'], ['膣内撮影', '370/膣内撮影'], ['ナンパ', '371/ナンパ'], ['Vibrator', '372/Vibrator'], ['調教', '373/調教'], ['treatment salon', '374/treatment salon'], ['フェチ', '375/フェチ'], ['Nice Booty', '376/Nice Booty'], ['Fair-skinned', '377/Fair-skinned'], ['Sexy Legs', '378/Sexy Legs'], ['Porn Star', '379/Porn Star'], ['Slender', '380/Slender'], ['Riding', '381/Riding'], ['Doggy Style', '382/Doggy Style'], ['Squirt', '383/Squirt'], ['Threesome', '384/Threesome'], ['Toy', '385/Toy'], ['Big Tits', '386/Big Tits'], ['Tit Fuck', '388/Tit Fuck'], ['MILF', '389/MILF'], ['Blowjob', '390/Blowjob'], ['Cumshot', '391/Cumshot'], ['Glabrousness', '392/Glabrousness'], ['Facial', '393/Facial'], ['Orgy', '394/Orgy'], ['Facesitting', '395/Facesitting'], ['Foreigner', '396/Foreigner'], ['Micro', '397/Micro'], ['Tribadism', '398/Tribadism'], ['Dirty Talk', '399/Dirty Talk'], ['Cunnilingus', '400/Cunnilingus'], ['Finger Fuck', '401/Finger Fuck'], ['Thong', '402/Thong'], ['Sex Toy', '403/Sex Toy'], ['Asian', '404/Asian'], ['Short Skirt', '405/Short Skirt'], ['Blowjobs', '406/Blowjobs'], ['Facials', '407/Facials'], ['Hitachi Vibration', '408/Hitachi Vibration'], ['Low Speck', '409/Low Speck'], ['Ｄeepthroat Ｇagｓ', '410/Ｄeepthroat Ｇagｓ'], ['Oral Cumshots', '411/Oral Cumshots'], ['Tits Stroke', '412/Tits Stroke'], ['Bashful Play', '413/Bashful Play'], ['Shower Room', '414/Shower Room'], ['Pantyhose･Fishnet P', '415/Pantyhose･Fishnet P'], ['Outdoor Sex', '416/Outdoor Sex'], ['Squirting', '417/Squirting'], ['Watersports', '418/Watersports'], ['Delivery stopped Movie', '419/Delivery stopped Movie'], ['Original Movies', '420/Original Movies'], ['Cum Inside', '422/Cum Inside'], ['Sex Toys', '423/Sex Toys'], ['Housewife with kids', '426/Housewife with kids'], ['Chubby', '428/Chubby'], ['Pantyhose', '429/Pantyhose'], ['Outdoor Fuck', '430/Outdoor Fuck'], ['Celebrity', '431/Celebrity'], ['Bang Gang', '432/Bang Gang'], ['Hot Springs', '434/Hot Springs'], ['乱交', '435/乱交'], ['金髪', '436/金髪'], ['Censored', '437/Censored'], ['pee', '438/pee'], ['Gansha', '439/Gansha'], ['Electric Massage Machine', '440/Electric Massage Machine'], ['尻フェチ', '441/尻フェチ'], ['Rotor', '442/Rotor'], ['SM', '443/SM'], ['W Blow', '444/W Blow'], ['Foreign Material', '445/Foreign Material'], ['Tie', '446/Tie'], ['Bareback', '447/Bareback'], ['3P ~', '448/3P ~'], ['Ball Licking', '449/Ball Licking'], ['Vaginal View', '450/Vaginal View'], ['Semen Drink', '451/Semen Drink'], ['顔射', '452/顔射'], ['Standing Back', '453/Standing Back'], ['イタズラ', '454/イタズラ'], ['Collar Play', '455/Collar Play'], ['Kiss', '456/Kiss'], ['Interview', '457/Interview'], ['Western', '458/Western'], ['Rim', '459/Rim'], ['VR', '460/VR'], ['Harem', '461/Harem'], ['baloon', '462/baloon'], ['Dick Strap', '463/Dick Strap'], ['Molesters train', '464/Molesters train'], ['Deep Throat', '465/Deep Throat'], ['Gape', '466/Gape'], ['Hardcore', '467/Hardcore'], ['Teen', '468/Teen'], ['Internal Cumshot', '469/Internal Cumshot'], ['Cum', '470/Cum'], ['Bukkake', '471/ Bukkake'], ['Facial', '472/ Facial'], ['Euro', '473/ Euro'], ['mouth ejaculation', '474/ mouth ejaculation'], ['Big Cock', '475/ Big Cock'], ['irrumatio(irrumation)', '476/ irrumatio(irrumation)'], ['Spitting', '477/ Spitting'], ['POV', '478/ POV'], ['Cum in Mouth', '479/ Cum in Mouth'], ['Face Fuck', '480/ Face Fuck'], ['Sex', '481/ Sex'], ['Oral cum', '482/ Oral cum'], ['Toe Licking', '483/Toe Licking'], ['CFNM', '484/ CFNM'], ['office', '485/ office'], ['Bondage', '486/ Bondage'], ['Hardcore', '487/ Hardcore'], ['Fetish', '488/ Fetish'], ['Big Cock', '489/Big Cock'], ['POV', '490/  POV'], ['Milf', '491/ Milf'], ['Blow Job', '492/ Blow Job'], ['3P ~', '493/  3P ~'], ['Taboo', '494/ Taboo'], ['Married woman', '495/ Married woman'], ['Gansha irrumatio(irrumation)', '496/Gansha irrumatio(irrumation)'], ['Cuckold', '497/ Cuckold'], ['W Blow', '498/ W Blow'], ['Hand Jobs', '499/ Hand Jobs'], ['Wrist Watch Fetish', '500/ Wrist Watch Fetish'], ['Table Oral Sex', '501/Table Oral Sex'], ['Cock Trampling', '502/ Cock Trampling'], ['Hand Job', '503/ Hand Job'], ['Cum Eating', '504/ Cum Eating'], ['Cum Swapping', '505/ Cum Swapping'], ['Couple', '506/ Couple'], ['Bareback', '507/ Bareback'], ['European Wife', '508/ European Wife'], ['Gansha', '509/ Gansha'], ['Shaved', '510/ Shaved'], ['Sperm licking man', '511/ Sperm licking man'], ['3P ~', '512/ 3P ~'], ['Euro', '513/Euro'], ['Teen', '514/ Teen'], ['Facial', '515/  Facial'], ['Incontinence', '516/Incontinence'], ['3P～', '517/3P～'], ['Outdoors', '518/ Outdoors'], ['Lesbian', '519/ Lesbian'], ['Blow Jobs', '520/ Blow Jobs'], ['Outdoorss', '521/ Outdoorss'], ['フェラ', '522/フェラ'], ['European', '523/ European'], ['Small Tits', '524/ Small Tits'], ['masterbation', '525/ masterbation'], ['Gonzo', '526/ Gonzo'], ['All Sex', '527/ All Sex'], ['Bareback', '528/  Bareback'], ['Western', '529/ Western'], ['Blow Jobs Lesbian', '530/ Blow Jobs Lesbian'], ['Creampie', '531/ Creampie'], ['Anal Sex', '532/ Anal Sex'], ['Oral', '533/Oral'], ['Go Hunting! Extra Edition', '534/Go Hunting! Extra Edition'], ['Extra Movie', '535/Extra Movie'], ['Sky high entertainment', '536/Sky high entertainment'], ['Dirty Minded Wife Advent', '537/Dirty Minded Wife Advent'], ['SKY ANGEL', '538/SKY ANGEL'], ['Gang bang', '539/Gang bang'], ['Special Agent', '540/Special Agent'], ['Tokyo Girls Collection', '541/Tokyo Girls Collection'], ['New Original Movie', '542/New Original Movie'], ['Kotobazeme', '543/Kotobazeme'], ['Matured', '544/Matured'], ['Exposed', '545/Exposed'], ['Legend Of Shima', '546/Legend Of Shima'], ['Big-tits', '547/Big-tits'], ['Cosplay', '548/Cosplay'], ['Prank', '549/Prank'], ['Pretty Tits', '550/Pretty Tits'], ['Pickup', '551/Pickup'], ['Sweet Ass', '552/Sweet Ass'], ['Cum-in-Mouth', '553/Cum-in-Mouth'], ['Swallow', '554/Swallow'], ['Slut', '555/Slut'], ['Exhibition', '556/Exhibition'], ['Swimsuit', '557/Swimsuit'], ['Onsen', '558/Onsen'], ['Look-alike', '559/Look-alike'], ['Sahved Pussy', '560/Sahved Pussy'], ['Gagging', '561/Gagging'], ['Hard', '562/Hard'], ['Cum-on-Face', '563/Cum-on-Face'], ['Peeing', '564/Peeing'], ['Car Sex', '565/Car Sex'], ['Pregnant', '566/Pregnant'], ['Milk', '567/Milk'], ['Widow', '568/Widow'], ['Suka', '569/Suka'], ['Housewives', '570/Housewives'], ['AV Idol', '571/AV Idol'], ['OL', '572/OL'], ['Loli', '573/Loli'], ['Tied', '574/Tied'], ['Bloomers', '575/Bloomers'], ['Uniform', '576/Uniform'], ['Piledriver', '577/Piledriver'], ['Tall', '578/Tall'], ['original', '579/original'], ['chijyo', '580/chijyo'], ['nicetitties', '581/nicetitties'], ['sixtynine', '582/sixtynine'], ['eatpussy', '583/eatpussy'], ['kyonyu', '584/kyonyu'], ['bikyaku', '585/bikyaku'], ['bishiri', '586/bishiri'], ['hame', '587/hame'], ['school_mizugi', '588/school_mizugi'], ['kounaihassha', '589/kounaihassha'], ['3p', '590/3p'], ['kosupre', '591/kosupre'], ['cogal', '592/cogal'], ['zamen', '593/zamen'], ['series', '594/series'], ['manguri', '595/manguri'], ['ryojoku', '596/ryojoku'], ['idol', '597/idol'], ['hatsuura', '598/hatsuura'], ['tittyfuck', '599/tittyfuck'], ['chikan', '600/chikan'], ['project', '601/project'], ['ingo', '602/ingo'], ['honyo', '603/honyo'], ['bontage', '604/bontage'], ['rankou', '605/rankou'], ['paipan', '606/paipan'], ['sokkuri', '607/sokkuri'], ['kyoshi', '608/kyoshi'], ['kokyoplay', '609/kokyoplay'], ['kireina_onesan', '610/kireina_onesan'], ['m_jo', '611/m_jo'], ['binyuu', '612/binyuu'], ['documentary', '613/documentary'], ['best', '614/best'], ['kusco', '615/kusco'], ['juudai', '616/juudai'], ['hentai', '617/hentai'], ['aokan', '618/aokan'], ['epuron', '619/epuron'], ['meido', '620/meido'], ['yokui', '621/yokui'], ['carsex', '622/carsex'], ['newhalf', '623/newhalf'], ['cyoushin', '624/cyoushin'], ['パイパン', '625/パイパン'], ['School Teacher', '626/School Teacher'], ['UP TO 60%OFF Weekly Sale - December 12 - December', '627/UP TO 60%OFF Weekly Sale - December 12 - December'], ['Pussy Camera', '629/Pussy Camera'], ['Female physician', '630/Female physician'], ['AV Idol (Mosaic)', '632/AV Idol (Mosaic)'], ['Interactive', '633/Interactive'], ['Voyeurism', '634/Voyeurism'], ['jeer', '635/jeer'], ['Comedy', '636/Comedy'], ['Heroine', '637/Heroine'], ['Cellphone Sex', '638/Cellphone Sex'], ['DECEMBER Sale! Sky Angel (DVD) $13.50', '639/DECEMBER Sale! Sky Angel (DVD) $13.50'], ['goodone', '640/goodone'], ['Hip Hop Girls', '641/Hip Hop Girls'], ['Cheekiness', '642/Cheekiness'], ['Image Video', '643/Image Video'], ['European', '644/European'], ['Police', '647/Police'], ['Combat Zone - Gonzo', '648/Combat Zone - Gonzo'], ['Gonzo', '650/Gonzo'], ['DECEMBER Sale! MIKADO (DVD) $10.50', '652/DECEMBER Sale! MIKADO (DVD) $10.50'], ['CARIBBEANCOM SUPER GIRLS Vol.1~5 (BD) $165.00 Sale', '656/CARIBBEANCOM SUPER GIRLS Vol.1~5 (BD) $165.00 Sale'], ['Other', '657/Other']]}]}, {'type_id': 'amateurjav', 'type_name': '素人AV', 'subcategories': {'key': 'genre', 'name': 'Genre', 'value': [['Amateur', '1/Amateur'], ['Documentary', '2/Documentary'], ['Nymphomaniac', '3/Nymphomaniac'], ['Picking Up Girls', '4/Picking Up Girls'], ['Married Woman', '5/Married Woman'], ['Gal', '6/Gal'], ['Big Vibrator', '7/Big Vibrator'], ['Beautiful Tits', '8/Beautiful Tits'], ['Cosplay', '9/Cosplay'], ['POV', '10/POV'], ['Slender', '11/Slender'], ['Gym Clothes', '12/Gym Clothes'], ['Schoolgirl', '13/Schoolgirl'], ['Tied Up', '14/Tied Up'], ['Creampie', '15/Creampie'], ['Masturbation', '16/Masturbation'], ['Mature Woman', '17/Mature Woman'], ['Handjob', '18/Handjob'], ['Esthetic massage', '19/Esthetic massage'], ['Compilation', '20/Compilation'], ['Couple', '21/Couple'], ['Sex Toys', '22/Sex Toys'], ['Slut', '23/Slut'], ['Variety', '24/Variety'], ['Facial', '25/Facial'], ['Office Lady', '26/Office Lady'], ['Voyeur', '27/Voyeur'], ['Over 4 Hours', '28/Over 4 Hours'], ['College Girl', '29/College Girl'], ['Multiple people', '30/Multiple people'], ['Young Wife', '31/Young Wife'], ['Adultery', '32/Adultery'], ['Big Tits', '33/Big Tits'], ['Squirting', '34/Squirting'], ['Older Sister', '35/Older Sister'], ['Lesbian', '36/Lesbian'], ['Pissing・Incontinence', '37/Pissing・Incontinence'], ['Vibrator', '38/Vibrator'], ['Various Worker', '39/Various Worker'], ['Titty Fuck', '40/Titty Fuck'], ['Other Fetishes', '41/Other Fetishes'], ['Shame・humiliation', '42/Shame・humiliation'], ['Cherry Boy', '43/Cherry Boy'], ['Featured Actress', '44/Featured Actress'], ['MILF', '45/MILF'], ['Club Hostess & Sex Worker', '46/Club Hostess & Sex Worker'], ['Pranks', '47/Pranks'], ['Incest', '48/Incest'], ['baby face', '49/baby face'], ['BDSM', '50/BDSM'], ['Car Sex', '51/Car Sex'], ['POV', '52/POV'], ['Beautiful Girl', '53/Beautiful Girl'], ['Ass Lover', '54/Ass Lover'], ['custom', '55/custom'], ['Lotion・Oil', '56/Lotion・Oil'], ['Orgy', '57/Orgy'], ['Sweating', '58/Sweating'], ['Female Teacher', '59/Female Teacher'], ['Uniform', '60/Uniform'], ['HD', '61/HD'], ['Deep Throat', '62/Deep Throat'], ['Shame', '63/Shame'], ['Quickie', '64/Quickie'], ['Miniskirt', '65/Miniskirt'], ['Nice Legs', '66/Nice Legs'], ['Nice butt', '67/Nice butt'], ['Kimono・Yukata', '68/Kimono・Yukata'], ['Maid', '69/Maid'], ['Lingerie', '70/Lingerie'], ['Debut', '71/Debut'], ['Drug・Aphrodisiac', '72/Drug・Aphrodisiac'], ['Blonde', '73/Blonde'], ['Foreign Imports', '74/Foreign Imports'], ['Nurse', '75/Nurse'], ['Princess & Mademoiselle', '76/Princess & Mademoiselle'], ['Molester', '77/Molester'], ['First shot', '78/First shot'], ['Anal', '79/Anal'], ['Sex Slave', '80/Sex Slave'], ['Huge Dick - Large Dick', '81/Huge Dick - Large Dick'], ['Foot Fetish', '82/Foot Fetish'], ['Obscene story', '83/Obscene story'], ['Confinement', '84/Confinement'], ['Big breasts', '85/Big breasts'], ['Outdoor', '86/Outdoor'], ['Genital Close-Up', '87/Genital Close-Up'], ['BUKKAKE', '88/BUKKAKE'], ['Shaved Pussy', '89/Shaved Pussy'], ['Small Breasts', '90/Small Breasts'], ['Enema', '91/Enema'], ['Pregnant', '92/Pregnant'], ['Stewardess・CA', '93/Stewardess・CA'], ['Female Doctor', '94/Female Doctor'], ['Face Sitting', '95/Face Sitting'], ['Urination', '96/Urination'], ['Rape', '97/Rape'], ['Insult', '98/Insult'], ['Sailor Uniform', '99/Sailor Uniform'], ['Bondage', '100/Bondage'], ['Swimsuits', '101/Swimsuits'], ['Rough Sex', '102/Rough Sex'], ['hand man', '103/hand man'], ['Footjob', '104/Footjob'], ['Hypnotism', '105/Hypnotism'], ['Delivery-only amateur', '106/Delivery-only amateur'], ['Transsexual', '107/Transsexual'], ['Massage Parlor', '109/Massage Parlor'], ['Hermaphrodite', '110/Hermaphrodite'], ['Female Soldier', '111/Female Soldier'], ['Drama', '112/Drama'], ['Knee-High Socks', '113/Knee-High Socks'], ['Object Insertion', '114/Object Insertion'], ['Big Asses', '115/Big Asses'], ['School', '116/School'], ['Caucasian Actress', '117/Caucasian Actress'], ['Bondage', '118/Bondage'], ['Tall Girl', '119/Tall Girl'], ['Glasses', '120/Glasses'], ['Reverse Pick Up', '121/Reverse Pick Up'], ['Private Tutor', '122/Private Tutor'], ['Gang Bang', '123/Gang Bang'], ['Ferramono', '124/Ferramono'], ['Intraoral ejaculation', '125/Intraoral ejaculation'], ['School Swimsuits', '126/School Swimsuits'], ['Sports', '127/Sports'], ['Hot Spring', '128/Hot Spring'], ['Chubby', '129/Chubby'], ['Older & Younger Sister', '130/Older & Younger Sister'], ['School Uniform', '131/School Uniform'], ['Homemade', '132/Homemade'], ['Virgin', '133/Virgin'], ['Priestess', '134/Priestess'], ['Widow', '135/Widow'], ['Secretary', '136/Secretary'], ['Shotacon', '137/Shotacon'], ['Fisting', '138/Fisting'], ['Stepmom', '139/Stepmom'], ['Fingering', '140/Fingering'], ['Drugs', '141/Drugs'], ['Housewife', '142/Housewife'], ['Drunk Girl', '143/Drunk Girl'], ['Shame', '144/Shame'], ['Clear', '145/Clear'], ['Career', '146/Career'], ['Promiscuous', '147/Promiscuous'], ['fetish', '148/fetish'], ['Secret filming', '149/Secret filming'], ['Multiplayer play', '150/Multiplayer play'], ['Insult', '151/Insult'], ['Training', '152/Training'], ['Rape', '153/Rape'], ['Nurse', '154/Nurse'], ['Exposed', '156/Exposed'], ['western things', '157/western things'], ['Scat', '158/Scat'], ['underwear', '159/underwear'], ['Idol & Celebrity', '160/Idol & Celebrity'], ['Breast Milk', '161/Breast Milk'], ['Cross Dresser', '162/Cross Dresser'], ['4 hours or more', '163/4 hours or more'], ['Kiss Kiss', '164/Kiss Kiss'], ['Reprint', '165/Reprint'], ['Non-nude Erotica', '166/Non-nude Erotica'], ['Sister', '167/Sister'], ['Massage', '168/Massage'], ['Cheating Wife', '169/Cheating Wife'], ['AF', '170/AF'], ['Black Man', '171/Black Man'], ['Care', '172/Care'], ['Golden Shower', '173/Golden Shower'], ['Tight binding', '174/Tight binding'], ['Model', '175/Model'], ['Idol Video', '176/Idol Video'], ['Gay', '177/Gay'], ['Muscular', '178/Muscular'], ['Scat', '179/Scat'], ['Kiss', '180/Kiss'], ['Cum Swallowing', '181/Cum Swallowing'], ['Action & Fighting', '182/Action & Fighting'], ['Female Anchor', '183/Female Anchor'], ['Martial Arts', '184/Martial Arts'], ['Stewardess', '185/Stewardess'], ['Instructor', '186/Instructor'], ['Suntan', '187/Suntan'], ['Leotards', '188/Leotards'], ['Others', '189/Others'], ['pantyhose', '190/pantyhose'], ['Masochist Man', '191/Masochist Man'], ['Beauty', '192/Beauty'], ['Race Queen', '193/Race Queen'], ['Female Detective', '194/Female Detective'], ['Hostess', '195/Hostess'], ['Boys Love', '196/Boys Love'], ['Tentacle', '197/Tentacle'], ['Omnibus', '198/Omnibus'], ['Special Effects', '199/Special Effects'], ['Rape', '200/Rape'], ['Asian Actress', '201/Asian Actress'], ['Torture & Rape', '202/Torture & Rape'], ['Constraint', '203/Constraint'], ['subjective work', '204/subjective work'], ['Masochist Girl', '205/Masochist Girl'], ['Small Breasts', '206/Small Breasts'], ['With bonus video only for MGS', '207/With bonus video only for MGS'], ['How To', '208/How To'], ['SOD group', '209/SOD group'], ['Sample video', '210/Sample video'], ['Female Ninja', '212/Female Ninja'], ['Toy', '213/Toy'], ['Horror', '214/Horror'], ['DMM Exclusive', '216/DMM Exclusive'], ['Hi-Vision (6000kbps)', '217/Hi-Vision (6000kbps)'], ['Huge Penis', '218/Huge Penis'], ['3P', '219/3P'], ['paizurimono', '220/paizurimono'], ['Harem', '221/Harem'], ['H杯', '222/H杯'], ['69', '223/69'], ['Pooping', '224/Pooping'], ['KIMONO', '225/KIMONO'], ['E杯', '226/E杯'], ['Sci-Fi', '227/Sci-Fi'], ['Short Hair', '228/Short Hair'], ['F杯', '229/F杯'], ['G杯', '230/G杯'], ['D杯', '231/D杯'], ['shortcut', '232/shortcut'], ['Small Breasts', '233/Small Breasts'], ['Dance', '234/Dance'], ['Petite', '235/Petite'], ['VR', '236/VR'], ['School Swimwear', '237/School Swimwear'], ['Slave', '238/Slave'], ['Huge Tits', '239/Huge Tits'], ['Pantyhose', '240/Pantyhose'], ['Entertainer', '241/Entertainer'], ['Blowjob', '242/Blowjob'], ['On sale December 1st', '243/On sale December 1st'], ['G-Spot', '244/G-Spot'], ['Lolicon', '245/Lolicon'], ['new manufacturer', '246/new manufacturer'], ['File', '247/File'], ['Cowgirl', '248/Cowgirl'], ['熟女  義母  近親相姦  騎乗位  シックスナイン  レズ', '249/熟女  義母  近親相姦  騎乗位  シックスナイン  レズ'], ['Base', '250/Base'], ['long hair', '251/long hair'], ['long hair', '252/long hair'], ['Fair Skin', '253/Fair Skin'], ['Lotion', '254/Lotion'], ['Hypnosis', '255/Hypnosis'], ['Abuse Mature Woman Married Woman Planning Solowork', '256/Abuse Mature Woman Married Woman Planning Solowork'], ['3P、4P', '257/3P、4P'], ['Nastiness・Hard system', '258/Nastiness・Hard system'], ['Black Hair', '259/Black Hair'], ['Cunnilingus Married Woman Affair Planning', '260/Cunnilingus Married Woman Affair Planning'], ['Abuse School Girls School Uniform Planning', '261/Abuse School Girls School Uniform Planning'], ['Brown Hair', '262/Brown Hair'], ['Swimsuit', '263/Swimsuit'], ['Actress Best Compilation', '264/Actress Best Compilation'], ['Ikebukuro', '265/Ikebukuro'], ['Shibuya', '266/Shibuya'], ['Sendai', '267/Sendai'], ['Nagoya', '268/Nagoya'], ['Osaka', '269/Osaka'], ['Ebisu', '270/Ebisu'], ['Shinjuku', '271/Shinjuku'], ['Yokohama', '272/Yokohama'], ['Harajuku', '273/Harajuku'], ['0Kawasaki', '274/0Kawasaki'], ['Ueno', '275/Ueno'], ['Obi', '276/Obi'], ['Sapporo', '277/Sapporo'], ['Oak', '278/Oak'], ['Shizuoka', '279/Shizuoka'], ['Akihabara', '280/Akihabara'], ['Mito', '281/Mito'], ['Yoyogi', '282/Yoyogi'], ['Takadanobaba', '283/Takadanobaba'], ['Natural', '284/Natural'], ['Highland', '285/Highland'], ['Fukushima', '286/Fukushima'], ['Adachi', '287/Adachi'], ['Odaiba', '288/Odaiba'], ['Shonan', '289/Shonan'], ['Gifu', '290/Gifu'], ['Water bridge', '291/Water bridge'], ['Shiga', '292/Shiga'], ['Yurakucho', '293/Yurakucho'], ['Korakuen', '294/Korakuen'], ['Gotanda', '295/Gotanda'], ['Toyosu', '296/Toyosu'], ['Nerima', '297/Nerima'], ['Ichikawa', '298/Ichikawa'], ['Akabane', '299/Akabane'], ['Yamaguchi', '300/Yamaguchi'], ['Musashi Kosugi', '301/Musashi Kosugi'], ['0Akita', '302/0Akita'], ['Nippori', '303/Nippori'], ['Gakugei University', '304/Gakugei University'], ['Roppongi', '305/Roppongi'], ['Sangenjaya', '306/Sangenjaya'], ['Hatagaya', '307/Hatagaya'], ['Shimane', '308/Shimane'], ['Okayama', '309/Okayama'], ['Maihama', '310/Maihama'], ['Mizukuchi', '311/Mizukuchi'], ['short hair', '312/short hair'], ['Idol', '313/Idol'], ['bikini', '314/bikini'], ['Cunnilingus', '315/Cunnilingus'], ['lesbian kiss', '316/lesbian kiss'], ['night crawling', '317/night crawling'], ['underwear', '318/underwear'], ['small breasts', '319/small breasts'], ['Buttjob', '320/Buttjob'], ['Delivery only', '321/Delivery only'], ['prostitute', '322/prostitute'], ['busty fetish', '323/busty fetish'], ['cum in mouth', '324/cum in mouth'], ['young wife', '325/young wife'], ['nurse', '326/nurse'], ['Judai (teens) with an E cup or higher', '328/Judai (teens) with an E cup or higher'], ['Cuckold', '329/Cuckold'], ['Bimbo Gal Bitch!', '330/Bimbo Gal Bitch!'], ['Lewd Nasty Lady', '331/Lewd Nasty Lady'], ['Orgy with nori! Crazy for multiple play!', '332/Orgy with nori! Crazy for multiple play!'], ['interview', '333/interview'], ['private server', '334/private server'], ['rapid fire', '335/rapid fire'], ['tsukasa', '336/tsukasa'], ['chest shot', '337/chest shot'], ['Sense of intimacy', '338/Sense of intimacy'], ['underwear', '339/underwear'], ['blow job', '340/blow job'], ['tatsu', '341/tatsu'], ['Self-portrait', '342/Self-portrait'], ['belly shot', '343/belly shot'], ['dating', '344/dating'], ['Lovey-dovey', '345/Lovey-dovey'], ['pierce', '346/pierce'], ['Slap', '347/Slap'], ['we are', '348/we are'], ['handjob firing', '349/handjob firing'], ['White', '350/White'], ['Hattori', '351/Hattori'], ['suit', '352/suit'], ['mow', '353/mow'], ['shower', '354/shower'], ['easy to die', '355/easy to die'], ['shido', '356/shido'], ['Iki roll', '357/Iki roll'], ['Squid', '358/Squid'], ['sportswear', '359/sportswear'], ['likewise', '360/likewise'], ['dildo', '361/dildo'], ['Awkward', '362/Awkward'], ['shyness', '363/shyness'], ['sensitive', '364/sensitive'], ['erotic voice', '365/erotic voice'], ['rotor', '366/rotor'], ['Obedience', '367/Obedience'], ['Naked', '368/Naked'], ['good at blow job', '369/good at blow job'], ['bloomers', '370/bloomers'], ['T-back', '371/T-back'], ['anal torture', '372/anal torture'], ['rubber creampie', '373/rubber creampie'], ['positive', '374/positive'], ['Ittetsu', '375/Ittetsu'], ['female subject', '376/female subject'], ['verbal attack', '377/verbal attack'], ['face sitting', '378/face sitting'], ['ass shot', '379/ass shot'], ['boots', '380/boots'], ['Fishnet tights', '381/Fishnet tights'], ['tide blow', '382/tide blow'], ['blindfold', '383/blindfold'], ['intercrural sex', '384/intercrural sex'], ['cleaning blowjob', '385/cleaning blowjob'], ['Piledriver', '386/Piledriver'], ['spanking', '387/spanking'], ['shame play', '388/shame play'], ['Shot', '389/Shot'], ['Tongue firing', '390/Tongue firing'], ['shave', '391/shave'], ['transformation', '392/transformation'], ['armpit licking', '393/armpit licking'], ['yukata', '394/yukata'], ['cast', '395/cast'], ['thighhighs', '396/thighhighs'], ['Peeing', '397/Peeing'], ['dialect', '398/dialect'], ['passionate', '399/passionate'], ['Iwashimizu', '400/Iwashimizu'], ['loungewear', '401/loungewear'], ['mirror', '402/mirror'], ['bath', '403/bath'], ['really like', '404/really like'], ['change clothes', '405/change clothes'], ['shower masturbation', '406/shower masturbation'], ['the person', '407/the person'], ['simian', '408/simian'], ['sawai', '409/sawai'], ['Christmas', '410/Christmas'], ['Drunk H', '411/Drunk H'], ['story', '412/story'], ['my commuting wife', '413/my commuting wife'], ['Odagiri', '414/Odagiri'], ['H that a girl invites', '415/H that a girl invites'], ['travel notes', '416/travel notes'], ['puberty', '417/puberty'], ['image', '418/image'], ['no makeup', '419/no makeup'], ['48 moves', '420/48 moves'], ['pick up', '421/pick up'], ['tsukino', '422/tsukino'], ['before good night', '423/before good night'], ['experience', '424/experience'], ['Rodeo', '425/Rodeo'], ['3D sound', '426/3D sound'], ['Okumura', '427/Okumura'], ['oil play', '428/oil play'], ['attacked', '429/attacked'], ['erotic gaze', '430/erotic gaze'], ['Kyudo', '431/Kyudo'], ['feeling in love', '432/feeling in love'], ['there is', '433/there is'], ['Vertical shot', '434/Vertical shot'], ['69', '435/69'], ['Titty fuck launch', '436/Titty fuck launch'], ['tennis wear', '437/tennis wear'], ['school water', '438/school water'], ['Takeda', '439/Takeda'], ['aoi', '440/aoi'], ['yoshimura', '441/yoshimura'], ['Sada pine', '442/Sada pine'], ['joe', '443/joe'], ['North', '444/North'], ['ichikawa', '445/ichikawa'], ['garter', '446/garter'], ['TKD', '447/TKD'], ['natsume', '448/natsume'], ['Sodai', '449/Sodai'], ['Boob Taku', '450/Boob Taku'], ['masturbator', '451/masturbator'], ['fixed camera', '452/fixed camera'], ['tony', '453/tony'], ['Gym suit', '454/Gym suit'], ['tachibana', '455/tachibana'], ['tall glamorous', '456/tall glamorous'], ['hatanaka', '457/hatanaka'], ['nurse clothes', '458/nurse clothes'], ['work clothes', '459/work clothes'], ['NTR', '460/NTR'], ['Fat peach shot', '461/Fat peach shot'], ['sex toys', '462/sex toys'], ['Dirty words', '463/Dirty words'], ['waitress', '464/waitress'], ['sexy', '465/sexy'], ['With bonus video only for MGS', '466/With bonus video only for MGS'], ['Samejima', '467/Samejima'], ['smartphone gonzo', '468/smartphone gonzo'], ['apron', '469/apron'], ['tights', '470/tights'], ['Uehara', '471/Uehara'], ['Nakadashi', '472/Nakadashi'], ['field', '473/field'], ['stockings', '474/stockings'], ['Cuckold', '475/Cuckold'], ['Constriction', '476/Constriction'], ['blond hair', '477/blond hair'], ['maid', '478/maid'], ['big butt', '479/big butt'], ['hi-vision', '480/hi-vision'], ['beautiful girl', '481/beautiful girl'], ['Gal', '482/Gal'], ['creampie', '483/creampie'], ['mini series', '484/mini series'], ['body piercing', '487/body piercing'], ['tattoo', '488/tattoo'], ['medium hair', '489/medium hair'], ['dark-skinned', '490/dark-skinned'], ['China dress', '491/China dress'], ['pantyhose tights', '492/pantyhose tights'], ['curly hair', '493/curly hair'], ['naked apron', '495/naked apron'], ['loose socks', '496/loose socks'], ['young wife', '497/young wife'], ['Tsundere', '498/Tsundere'], ['Cusco', '499/Cusco'], ['foreigners', '500/foreigners'], ['campaign girl', '501/campaign girl'], ['bodycon', '502/bodycon'], ['Bunny girl', '503/Bunny girl'], ['miniskirt police', '504/miniskirt police'], ['bus guide', '505/bus guide'], ['Delusion', '507/Delusion'], ['childhood friend', '508/childhood friend'], ['anime character', '509/anime character'], ['Love comedy', '510/Love comedy'], ['look-alike', '511/look-alike'], ['gothic lolita', '512/gothic lolita'], ['confession of experience', '513/confession of experience'], ['Vertical video recommended for smartphones', '515/Vertical video recommended for smartphones'], ['Princess', '516/Princess'], ['bitch', '517/bitch'], ['back', '518/back'], ['bride', '519/bride'], ['drinking party', '520/drinking party'], ['health soap', '521/health soap'], ['Limited time sale', '522/Limited time sale'], ['business attire', '523/business attire'], ['hotel', '524/hotel'], ['trip', '526/trip'], ['soft body', '527/soft body'], ['Acme orgasm', '528/Acme orgasm'], ['female boss', '529/female boss'], ['aunt', '530/aunt'], ['Mom friend', '532/Mom friend'], ['athlete', '533/athlete'], ['cheerleader', '534/cheerleader'], ['no panties', '535/no panties'], ['club activities manager', '536/club activities manager'], ['interview', '537/interview'], ['no bra', '538/no bra'], ['nipple slip', '539/nipple slip'], ['celebrity', '540/celebrity'], ['writing brush', '541/writing brush'], ['incontinence', '542/incontinence'], ['Choking', '543/Choking'], ['in rubber', '544/in rubber'], ['underwear', '545/underwear'], ['hostesses', '546/hostesses'], ['beautiful mature woman', '547/beautiful mature woman'], ['Thirty Road', '548/Thirty Road'], ['Forty Road', '549/Forty Road'], ['Fifty Road', '551/Fifty Road'], ['sixty road', '552/sixty road'], ['Full high definition (FHD)', '553/Full high definition (FHD)'], ['clothes', '554/clothes'], ['yoga', '555/yoga'], ['Side shot', '556/Side shot'], ['grandma', '557/grandma'], ['grandfather', '558/grandfather'], ['acme', '559/acme'], ['ruins', '560/ruins'], ['whitening', '561/whitening'], ['oil lotion', '562/oil lotion'], ['drooling', '563/drooling'], ['high school girl', '564/high school girl'], ['place', '565/place'], ['Hayashi', '566/Hayashi'], ['white eyes', '567/white eyes'], ['shiro', '568/shiro'], ['Samejima', '569/Samejima'], ['Tatsu', '570/Tatsu'], ['brutal expression', '571/brutal expression'], ['Nuru Camp △', '572/Nuru Camp △'], ['Download only', '573/Download only'], ['limited time', '574/limited time'], ['I cup', '575/I cup'], ['man squirting', '577/man squirting'], ['J cup', '578/J cup'], ['university student', '579/university student'], ['Prestige 20th anniversary special project', '580/Prestige 20th anniversary special project'], ['sex education', '581/sex education'], ['Limited time sale', '582/Limited time sale'], ['Daisy Hold', '583/Daisy Hold'], ['half', '584/half'], ['multiple play', '585/multiple play'], ['PICKUPAmateur', '586/PICKUPAmateur'], ['Receptionist', '587/Receptionist'], ['mask, mask', '588/mask, mask'], ['女王様', '589/女王様'], ['レズビアン', '590/レズビアン'], ['Close relatives ●', '591/Close relatives ●'], ['HD', '592/HD'], ['4K', '593/4K'], ['罵倒', '594/罵倒'], ['東京恋人他30％OFF', '595/東京恋人他30％OFF'], ['しろうとちゃん。他30％OFF', '596/しろうとちゃん。他30％OFF'], ['鼻フック', '597/鼻フック'], ['MOON FORCE他30％OFF', '598/MOON FORCE他30％OFF'], ['素人ホイホイZ他30％OFF', '599/素人ホイホイZ他30％OFF'], ['オタク', '600/オタク'], ['俺の素人-Z-他30％OFF', '601/俺の素人-Z-他30％OFF'], ['素人ホイホイLOVER他30％OFF', '602/素人ホイホイLOVER他30％OFF'], ['FANZA配信限定', '603/FANZA配信限定'], ['GALちゃん。他30％OFF', '604/GALちゃん。他30％OFF'], ['まんまんランド他30％OFF', '605/まんまんランド他30％OFF'], ['ION イイ女を寝取りたい他30％OFF', '606/ION イイ女を寝取りたい他30％OFF'], ['いんすた他30％OFF', '607/いんすた他30％OFF'], ['AI生成作品', '608/AI生成作品'], ['Legjob', '609/Legjob'], ['Personal photography', '610/Personal photography'], ['特典画像付き', '611/特典画像付き'], ['actress', '613/actress']]}, 'groups': []}, {'type_id': 'reducing-mosaic', 'type_name': '无码破解', 'subcategories': None, 'groups': []}, {'type_id': 'animation', 'type_name': 'H动画,H动漫', 'subcategories': {'key': 'sub', 'name': 'Sub', 'value': [['H animation_Censored', 'CensoredAnimation'], ['H animation_Uncensored', 'UncensoredAnimation'], ['H_3D animation', 'tdAnimation']]}, 'groups': []}, {'type_id': 'dt', 'type_name': '国产自拍', 'subcategories': None, 'groups': []}, {'type_id': '18H', 'type_name': '18H漫画', 'subcategories': {'key': 'sub', 'name': 'Sub', 'value': [['18H短篇、同人', 'doujin']]}, 'groups': []}, {'type_id': 'cg', 'type_name': '写真图片', 'subcategories': {'key': 'sub', 'name': 'Sub', 'value': [['國產寫真', 'cwp']]}, 'groups': [{'key': 'maker', 'name': 'Maker', 'value': [['Bejean On Line', 'Bejean On Line'], ['Bomb.tv', 'Bomb.tv'], ['DGC', 'DGC'], ['Graphis Gals', 'Graphis Gals'], ['Graphis Hatsunugi', 'Graphis Hatsunugi'], ['image.tv', 'image.tv'], ['Sabra.net', 'Sabra.net'], ['S-Cute', 'S-Cute'], ['X-City', 'X-City'], ['YS Web', 'YS Web']]}, {'key': 'cwp_maker', 'name': '國產寫真', 'value': [['3AGirl AAA女郎', '3AGirl AAA女郎'], ['ROSI寫真', 'ROSI寫真'], ['RU1MM 如壹寫真', 'RU1MM 如壹寫真'], ['DISI第四印象', 'DISI第四印象']]}]}, {'type_id': 'novel', 'type_name': '小说', 'subcategories': {'key': 'sub', 'name': 'Sub', 'value': [['學生校園', '學生校園'], ['職場激情', '職場激情'], ['經驗故事', '經驗故事'], ['暴力虐待', '暴力虐待'], ['不倫戀情', '不倫戀情'], ['群體換伴', '群體換伴'], ['人妻熟女', '人妻熟女'], ['科學幻想', '科學幻想'], ['其他故事', '其他故事'], ['玄幻仙俠', '玄幻仙俠'], ['動漫修改', '動漫修改'], ['長篇連載', '長篇連載']]}, 'groups': []}]
LEGACY_TID = {}
QUALITY_ORDER = ("1080", "720", "540", "480", "360")
_CACHE_DIR = None
_CACHE_MAX_FILES = 8
_CACHE_MAX_BYTES = 400 * 1024 * 1024
_CACHE_MAX_AGE = 6 * 3600
_STREAM_PORT = 0


class _PureAES128:
    _S = (
        99,124,119,123,242,107,111,197,48,1,103,43,254,215,171,118,202,130,201,125,250,89,71,240,
        173,212,162,175,156,164,114,192,183,253,147,38,54,63,247,204,52,165,229,241,113,216,49,21,
        4,199,35,195,24,150,5,154,7,18,128,226,235,39,178,117,9,131,44,26,27,110,90,160,82,59,214,
        179,41,227,47,132,83,209,0,237,32,252,177,91,106,203,190,57,74,76,88,207,208,239,170,251,67,
        77,51,133,69,249,2,127,80,60,159,168,81,163,64,143,146,157,56,245,188,182,218,33,16,255,243,
        210,205,12,19,236,95,151,68,23,196,167,126,61,100,93,25,115,96,129,79,220,34,42,144,136,70,
        238,184,20,222,94,11,219,224,50,58,10,73,6,36,92,194,211,172,98,145,149,228,121,231,200,55,
        109,141,213,78,169,108,86,244,234,101,122,174,8,186,120,37,46,28,166,180,198,232,221,116,31,
        75,189,139,138,112,62,181,102,72,3,246,14,97,53,87,185,134,193,29,158,225,248,152,17,105,
        217,142,148,155,30,135,233,206,85,40,223,140,161,137,13,191,230,66,104,65,153,45,15,176,84,
        187,22
    )
    _RCON = (0x00,0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1B,0x36)

    def __init__(self, key):
        if len(key) != 16:
            raise ValueError("AES-128 only")
        self._rk = self._expand(key)

    def _expand(self, key):
        s = self._S
        w = list(key)
        for i in range(4, 44):
            t0, t1, t2, t3 = w[-4], w[-3], w[-2], w[-1]
            if i % 4 == 0:
                t0, t1, t2, t3 = s[t1], s[t2], s[t3], s[t0]
                t0 ^= self._RCON[i // 4]
            base = (i - 4) * 4
            w.extend((w[base] ^ t0, w[base + 1] ^ t1, w[base + 2] ^ t2, w[base + 3] ^ t3))
        return w

    @staticmethod
    def _xtime(a):
        return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else ((a << 1) & 0xFF)

    def encrypt_block(self, block):
        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[i]
        for rnd in range(1, 10):
            s = [self._S[b] for b in s]
            s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
                 s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                t = a ^ b ^ c0 ^ d
                u = a
                a ^= t ^ self._xtime(a ^ b)
                b ^= t ^ self._xtime(b ^ c0)
                c0 ^= t ^ self._xtime(c0 ^ d)
                d ^= t ^ self._xtime(d ^ u)
                s[i], s[i + 1], s[i + 2], s[i + 3] = a, b, c0, d
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
        s = [self._S[b] for b in s]
        s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
             s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
        for i in range(16):
            s[i] ^= rk[160 + i]
        return bytes(s)

    def decrypt_block(self, block):
        def mul(a, b):
            p = 0
            for _ in range(8):
                if b & 1:
                    p ^= a
                hi = a & 0x80
                a = (a << 1) & 0xFF
                if hi:
                    a ^= 0x1B
                b >>= 1
            return p

        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[160 + i]
        for rnd in range(9, 0, -1):
            s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
                 s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
            s = [self._SI[b] for b in s]
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                s[i] = mul(a, 0x0E) ^ mul(b, 0x0B) ^ mul(c0, 0x0D) ^ mul(d, 0x09)
                s[i + 1] = mul(a, 0x09) ^ mul(b, 0x0E) ^ mul(c0, 0x0B) ^ mul(d, 0x0D)
                s[i + 2] = mul(a, 0x0D) ^ mul(b, 0x09) ^ mul(c0, 0x0E) ^ mul(d, 0x0B)
                s[i + 3] = mul(a, 0x0B) ^ mul(b, 0x0D) ^ mul(c0, 0x09) ^ mul(d, 0x0E)
        s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
             s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
        s = [self._SI[b] for b in s]
        for i in range(16):
            s[i] ^= rk[i]
        return bytes(s)


_PureAES128._SI = tuple({v: i for i, v in enumerate(_PureAES128._S)}[i] for i in range(256))


def _aes_is_fast():
    return AES_BACKEND in ("cryptography", "pycryptodome")


def _pure_ctr_decrypt(key, counter, data):
    if not data:
        return b""
    counter = counter[:16].ljust(16, b"\0") if len(counter) >= 16 else counter.ljust(16, b"\0")
    aes = _PureAES128(key)
    ctr = int.from_bytes(counter, "big")
    out = bytearray()
    for offset in range(0, len(data), 16):
        ks = aes.encrypt_block(ctr.to_bytes(16, "big"))
        ctr = (ctr + 1) & ((1 << 128) - 1)
        chunk = data[offset:offset + 16]
        out.extend(c ^ k for c, k in zip(chunk, ks))
    return bytes(out)


def _pure_cbc_decrypt(key, iv, data):
    if not data:
        return b""
    if len(data) % 16:
        data = data[:len(data) - (len(data) % 16)]
    aes = _PureAES128(key)
    prev = (iv[:16] if len(iv) >= 16 else iv).ljust(16, b"\0")
    out = bytearray()
    for i in range(0, len(data), 16):
        block = data[i:i + 16]
        dec = aes.decrypt_block(block)
        out.extend(d ^ p for d, p in zip(dec, prev))
        prev = block
    return bytes(out)


def _aes_ctr_decrypt(key, counter, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CTR(counter)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CTR, nonce=b"", initial_value=counter).decrypt(data)
    return _pure_ctr_decrypt(key, counter, data)


def _aes_cbc_decrypt(key, iv, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CBC, iv).decrypt(data)
    return _pure_cbc_decrypt(key, iv, data)


def _cache_dir():
    global _CACHE_DIR
    if _CACHE_DIR and os.path.isdir(_CACHE_DIR):
        return _CACHE_DIR
    roots = (
        "/data/user/0/com.fongmi.android.oktv/cache",
        "/data/data/com.fongmi.android.oktv/cache",
        "/data/user/0/com.fongmi.android.tv/cache",
        "/data/data/com.fongmi.android.tv/cache",
        "/sdcard/Android/data/com.fongmi.android.oktv/cache",
        "/sdcard/Android/data/com.fongmi.android.tv/cache",
        "/sdcard/Download",
    )
    candidates = [os.path.join(root, "spider_cache") for root in roots]
    try:
        candidates.append(os.path.join(tempfile.gettempdir(), "spider_cache"))
    except Exception:
        pass
    try:
        candidates.append(os.path.join(os.getcwd(), "spider_cache"))
    except Exception:
        pass
    for path in candidates:
        try:
            os.makedirs(path, exist_ok=True)
            test = os.path.join(path, ".w")
            with open(test, "wb") as fh:
                fh.write(b"1")
            os.remove(test)
            _CACHE_DIR = path
            return path
        except Exception:
            continue
    _CACHE_DIR = tempfile.mkdtemp(prefix="spider_cache_")
    return _CACHE_DIR


def _get(url, headers=None, timeout=30, attempts=3):
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9", "Cookie": "YES_Eighteen=IamOverEighteenYearsOld"}
    if headers:
        h.update(headers)
    last = None
    for i in range(attempts):
        try:
            r = requests.get(url, headers=h, timeout=timeout)
            r.raise_for_status()
            r.encoding = r.encoding or "utf-8"
            if not r.text:
                raise RuntimeError("empty response")
            return r.text
        except Exception as err:
            last = err
            time.sleep(0.6 * (i + 1))
    raise RuntimeError("fetch failed: %s %s" % (url, last))


def _brand():
    return base64.b64decode(_BRAND_B64).decode("utf-8")


def _brand_mark(remark):
    brand = _brand()
    text = re.sub(r"[\s\u3000\u00a0]+", " ", str(remark or "")).strip()
    if not text:
        return brand
    if text.startswith(brand):
        return text
    return brand + " · " + text


def _stamp(result):
    rows = result.get("list") if isinstance(result, dict) else None
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, dict):
                row["vod_remarks"] = _brand_mark(row.get("vod_remarks"))
    return result


def _item(x):
    x = x or {}
    return {
        "vod_id": str(x.get("vod_id") or ""),
        "vod_name": str(x.get("vod_name") or ""),
        "vod_pic": str(x.get("vod_pic") or ""),
        "vod_remarks": _brand_mark(x.get("vod_remarks")),
        "vod_content": str(x.get("vod_content") or ""),
    }


def _media_total(vid):
    return 0


def _media_range(vid, start, end):
    return b""


def _stream_params(path):
    parsed = urlparse(path)
    q = parse_qs(parsed.query)
    vid = (q.get("vid") or q.get("id") or [""])[0]
    if not vid:
        vid = parsed.path.rsplit("/", 1)[-1].split(".")[0]
    return {"vid": vid, "q": (q.get("q") or [""])[0]}


def _parse_range(value, total):
    text = str(value or "").strip().lower()
    if not text.startswith("bytes=") or not total:
        return None
    spec = text[6:].split(",")[0].strip()
    if "-" not in spec:
        return None
    left, right = spec.split("-", 1)
    if not left:
        if not right.isdigit():
            return None
        length = min(int(right), total)
        return (total - length, total - 1) if length else "unsatisfiable"
    if not left.isdigit():
        return None
    start = int(left)
    end = int(right) if right.isdigit() else total - 1
    end = min(end, total - 1)
    if start >= total or start > end:
        return "unsatisfiable"
    return start, end


class _StreamHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        return None

    def _fail(self, code, message):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(message)))
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(message)
        except OSError:
            pass

    def do_HEAD(self):
        self._serve(False)

    def do_GET(self):
        self._serve(True)

    def _serve(self, body):
        route = urlparse(self.path).path
        if not route.endswith(".mp4"):
            self._fail(404, b"not found")
            return
        params = _stream_params(self.path)
        total = _media_total(params["vid"])
        if not params["vid"] or not total:
            self._fail(502, b"media session failed")
            return
        requested = _parse_range(self.headers.get("Range"), total)
        if requested == "unsatisfiable":
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % total)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            return
        start, end = requested if requested else (0, total - 1)
        data = _media_range(params["vid"], start, end) if body else b""
        self.send_response(206 if requested else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(data)))
        if requested:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, total))
        self.end_headers()
        if body and data:
            try:
                self.wfile.write(data)
            except Exception:
                self.close_connection = True


def _start_stream_server():
    global _STREAM_PORT
    if _STREAM_PORT:
        return _STREAM_PORT
    for port in range(9990, 10000):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), _StreamHandler)
        except OSError:
            continue
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _STREAM_PORT = port
        return port
    return 0


def _clean_text(text):
    from html import unescape
    return unescape(re.sub(r"<[^>]+>", "", str(text or ""))).strip()


def _parse_cards(html_text):
    rows = []
    seen = set()
    for block in re.split(r"<div class='post[ ']", html_text or "")[1:]:
        m = re.search(r'href="https?://[^"/]+/zh/([^"]+_content/[^"]+)"', block)
        if not m:
            continue
        path = m.group(1)
        if path in seen:
            continue
        seen.add(path)
        img = re.search(r"<img[^>]+src='([^']+)'", block)
        title = re.search(r"<h3[^>]*><a[^>]*>(.*?)</a>", block, re.S)
        meta = re.search(r"<div class='meta'>(.*?)</div>", block, re.S)
        rows.append(_item({
            "vod_id": path,
            "vod_name": _clean_text(title.group(1)) if title else path,
            "vod_pic": img.group(1) if img else "",
            "vod_remarks": _clean_text(meta.group(1)) if meta else "",
        }))
    return rows


def _pagecount(html_text):
    nums = []
    for m in re.finditer(r"href=[\"'][^\"']*(?:_list/|_category/|_search/|_makersr/)[^\"']*?/(\d+)\.html", html_text or ""):
        nums.append(int(m.group(1)))
    return max(nums) if nums else 1


def _detail_path(raw):
    text = str(raw or "").strip().split("|")[0]
    m = re.search(r"(?:(?:zh|en)/)?([A-Za-z0-9\-]+_content/.+?\.html)", text)
    if m:
        return m.group(1)
    return text.strip("/")


def _page_url(token):
    path = _detail_path(token)
    if path:
        return SITE + "/zh/" + path
    return SITE + "/"


def _mv_vars(html_text):
    out = {}
    for name in ("hadeedg252", "hcdeedg252", "argdeqweqweqwe", "hdddedg252"):
        m = re.search(name + r"\s*=\s*'([^']*)'", html_text or "")
        if m:
            out[name] = m.group(1)
            continue
        m = re.search(name + r"\s*=\s*(\d+)", html_text or "")
        if m:
            out[name] = m.group(1)
    return out


def _mv_entries(html_text):
    entries = {}
    for m in re.finditer(r"mvarr\['([^']+)'\]\s*=\s*\[(.*?)\];", html_text or "", re.S):
        strings = [a or b for a, b in re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", m.group(2))]
        rows = []
        for i in range(0, len(strings) - 5, 6):
            rows.append(strings[i:i + 6])
        if rows:
            entries[m.group(1)] = rows
    return entries


def _mv_decrypt(enc, vmap):
    try:
        hadeed = int(vmap.get("hadeedg252") or 0)
        hc = int(vmap.get("hcdeedg252") or 0)
        base = hc if hc <= 25 else hc % 25
        sep = chr(base + 97)
        chars = []
        for piece in str(enc).split(sep):
            if piece == "":
                continue
            chars.append(chr(int(piece, base) ^ hadeed))
        raw = base64.b64decode("".join(chars))
        key = str(vmap.get("argdeqweqweqwe") or "").encode("utf-8")
        iv = str(vmap.get("hdddedg252") or "").encode("utf-8")
        plain = _aes_cbc_decrypt(key, iv, raw)
        if plain:
            pad = plain[-1]
            if 1 <= pad <= 16 and plain[-pad:] == bytes([pad]) * pad:
                plain = plain[:-pad]
        return plain.decode("utf-8", "ignore")
    except Exception:
        return ""


def _mv_url(html_text, key, idx):
    entries = _mv_entries(html_text)
    rows = entries.get(str(key)) or []
    if idx < 0 or idx >= len(rows):
        return ""
    entry = rows[idx]
    middle = _mv_decrypt(entry[1], _mv_vars(html_text))
    if not middle:
        return ""
    url = str(entry[3]) + middle + str(entry[4])
    if url.startswith("//"):
        url = "https:" + url
    if not url.startswith(("http://", "https://")):
        return ""
    try:
        page = _get(url, headers={"Referer": SITE + "/"})
    except Exception:
        return ""
    m = re.search(r"https?://[^\s\"<>']+\.m3u8[^\s\"<>']*", page)
    if m:
        return m.group(0)
    for m in re.finditer(r"https?://[^\s\"<>']+\.mp4[^\s\"<>']*", page):
        if "9smv" not in m.group(0):
            return m.group(0)
    return ""


class Spider(_BaseSpider):
    def getName(self):
        return "mjv015"

    def isVideoFormat(self, url):
        u = str(url or "").lower()
        return any(k in u for k in (".mp4", ".m3u8", "video_mp4", "mime_type=video"))

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def download(self, path, url):
        return ""

    def liveContent(self):
        return {}

    def isVPAYard(self, flag):
        return False

    def action(self, action):
        return ""

    def init(self, extend=""):
        return None

    def destroy(self):
        return None

    def homeContent(self, filter):
        class_list = [
            {"type_id": c["type_id"], "type_name": c["type_name"]}
            for c in CATEGORY_TREE
        ]
        filters = {}
        for c in CATEGORY_TREE:
            groups = []
            source_groups = []
            if c.get("subcategories"):
                source_groups.append(c["subcategories"])
            source_groups.extend(c.get("groups", []))
            for g in source_groups:
                opts = [{"n": n, "v": v} for n, v in g.get("value", [])]
                if not opts:
                    continue
                values = [{"n": "全部", "v": ""}]
                values += opts
                groups.append({"key": g["key"], "name": g["name"], "value": values})
            filters[c["type_id"]] = groups
        return _stamp({"class": class_list, "filters": filters, "list": []})

    def homeVideoContent(self):
        try:
            html_text = _get(SITE + "/zh/chinese_list/all/1.html", headers={"Referer": SITE + "/"})
            return _stamp({"list": _parse_cards(html_text)})
        except Exception:
            return _stamp({"list": []})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        raw = str(tid or "").strip().split("/")[0]
        base = LEGACY_TID.get(raw, raw)
        cat = None
        for c in CATEGORY_TREE:
            if c["type_id"] == base:
                cat = c
                break
        if cat is None:
            cat = CATEGORY_TREE[0]
            base = cat["type_id"]
        if isinstance(extend, str) and extend:
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        if not isinstance(extend, dict):
            extend = {}
        slug = base
        if slug == "news":
            url = SITE + "/zh/content_news/all/" + time.strftime("%Y-%m-%d") + ".html"
        else:
            sub_v = str(extend.get("sub") or "")
            maker_v = str(extend.get("maker") or "")
            genre_v = str(extend.get("genre") or "")
            cwp_v = str(extend.get("cwp_maker") or "")
            if sub_v and slug in ("animation", "18H", "cg"):
                url = SITE + "/zh/" + sub_v + "_list/all/" + str(page) + ".html"
            elif slug == "cg" and cwp_v:
                url = SITE + "/zh/cwp_search/all/" + cwp_v + "/" + str(page) + ".html"
            elif slug == "cg" and maker_v:
                url = SITE + "/zh/cg_search/all/" + maker_v + "/" + str(page) + ".html"
            elif slug == "novel" and sub_v:
                url = SITE + "/zh/novel_search/all/" + sub_v + "/" + str(page) + ".html"
            elif maker_v:
                url = SITE + "/zh/" + slug + "_makersr/" + maker_v + "/" + str(page) + ".html"
            elif genre_v:
                url = SITE + "/zh/" + slug + "_category/" + genre_v + "/" + str(page) + ".html"
            else:
                url = SITE + "/zh/" + slug + "_list/all/" + str(page) + ".html"
        try:
            html_text = _get(url, headers={"Referer": SITE + "/"})
        except Exception:
            return _stamp({"page": page, "pagecount": 1, "limit": 0, "total": 0, "list": []})
        rows = _parse_cards(html_text)
        pagecount = 1 if slug == "news" else _pagecount(html_text)
        return _stamp({"page": page, "pagecount": pagecount, "limit": len(rows), "total": pagecount * len(rows), "list": rows})

    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        url = SITE + "/zh/fc_search/all/" + quote(str(key or "")) + "/" + str(page) + ".html"
        try:
            html_text = _get(url, headers={"Referer": SITE + "/"})
        except Exception:
            return _stamp({"page": page, "pagecount": 1, "limit": 0, "total": 0, "list": []})
        rows = _parse_cards(html_text)
        pagecount = _pagecount(html_text)
        return _stamp({"page": page, "pagecount": pagecount, "limit": len(rows), "total": pagecount * len(rows), "list": rows})

    def detailContent(self, ids):
        sid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        path = _detail_path(sid)
        name = ""
        pic = ""
        content = ""
        remarks = ""
        play_from = ""
        play_url = ""
        try:
            html_text = _get(SITE + "/zh/" + path, headers={"Referer": SITE + "/"})
        except Exception:
            html_text = ""
        if html_text:
            m = re.search(r'"thumbnailUrl":"([^"]+)"', html_text)
            if m:
                pic = m.group(1)
            if not pic:
                m = re.search(r'player-wrap[^>]*>\s*<img src="([^"]+)"', html_text)
                if m:
                    pic = m.group(1)
            m = re.search(r"<h1><b>(.*?)</b></h1>", html_text, re.S)
            if m:
                name = _clean_text(m.group(1))
            if not name:
                m = re.search(r'"name":"([^"]+)"', html_text)
                if m:
                    name = m.group(1)
            m = re.search(r'"uploadDate":"([^"]+)"', html_text)
            if m:
                remarks = m.group(1)
            m = re.search(r"<meta name='description' content='([^']*)'", html_text)
            if m:
                content = m.group(1)
            entries = _mv_entries(html_text)
            if entries:
                eps = []
                for key in sorted(entries):
                    rows = entries[key]
                    for i, entry in enumerate(rows):
                        res = re.search(r"numresolution=(\d+)", str(entry[3]))
                        label = (res.group(1) + "P") if res else str(key)
                        if len(rows) > 1:
                            label = label + "-" + str(i + 1)
                        eps.append(label + "$" + path + "|" + str(key) + "|" + str(i))
                play_from = "vfcz"
                play_url = "#".join(eps)
            else:
                play_from = "官網"
                play_url = "播放$" + path + "|web|0"
        return _stamp({"list": [{
            "vod_id": path,
            "vod_name": name,
            "vod_pic": pic,
            "vod_year": "",
            "vod_area": "",
            "vod_director": "",
            "vod_actor": "",
            "vod_content": content,
            "vod_remarks": _brand_mark(remarks),
            "vod_play_from": play_from,
            "vod_play_url": play_url,
        }]})

    def _extract_direct(self, flag, vid):
        parts = str(vid or "").split("|")
        if len(parts) < 3 or parts[1] == "web":
            return "", {}
        path = _detail_path(vid)
        try:
            idx = int(parts[2])
        except (TypeError, ValueError):
            idx = 0
        try:
            html_text = _get(SITE + "/zh/" + path, headers={"Referer": SITE + "/"})
        except Exception:
            return "", {}
        url = _mv_url(html_text, parts[1], idx)
        if not url:
            return "", {}
        return url, {"Referer": SITE + "/zh/" + path}

    def playerContent(self, flag, id, vipFlags=None):
        direct = ""
        direct_header = {}
        try:
            direct, direct_header = self._extract_direct(flag, id)
        except Exception:
            direct, direct_header = "", {}
        direct = str(direct or "").strip()
        if direct.startswith(("http://", "https://")):
            header = {"User-Agent": MEDIA_UA}
            if isinstance(direct_header, dict):
                header.update(direct_header)
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": direct,
                "header": header,
            }
        proxy = ""
        try:
            if hasattr(self, "getProxyUrl"):
                proxy = (self.getProxyUrl() or "").strip()
        except Exception:
            proxy = ""
        if proxy:
            sep = "&" if "?" in proxy else "?"
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": proxy + sep + urlencode({"id": str(id), "q": "1080"}),
                "header": {"User-Agent": MEDIA_UA},
            }
        port = 0
        try:
            port = _start_stream_server()
        except Exception:
            port = 0
        if port:
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": "http://127.0.0.1:%d/stream.mp4?%s" % (port, urlencode({"vid": str(id), "q": "1080"})),
                "header": {"User-Agent": UA},
            }
        return {
            "parse": 1,
            "jx": 0,
            "playUrl": "",
            "url": _page_url(id),
            "header": {"User-Agent": UA},
        }

    def proxy(self, param):
        return self.localProxy(param)

    def localProxy(self, param):
        param = param or {}
        vid = str(param.get("vid") or param.get("id") or param.get("mediaId") or "").strip()
        if not vid:
            for key, value in param.items():
                text = str(value or "").strip()
                if text.isdigit() and len(text) >= 10:
                    vid = text
                    break
        if not vid:
            return [400, "text/plain; charset=utf-8", b"missing vid"]
        return [500, "text/plain; charset=utf-8", b"media source not implemented"]


def _bind_brand():
    for name in ("homeContent", "homeVideoContent", "categoryContent", "searchContent", "detailContent"):
        method = getattr(Spider, name, None)
        if method is None:
            continue
        def make(fn):
            def inner(*args, **kwargs):
                return _stamp(fn(*args, **kwargs))
            return inner
        setattr(Spider, name, make(method))


_bind_brand()
