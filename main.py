import csv
import hashlib
import hmac
import secrets
from pathlib import Path
from datetime import datetime
from getpass import getpass
from collections import Counter
ROOT = Path(__file__).resolve().parent
FIELDS = ['id', 'type', 'category', 'color', 'location', 'description', 'owner', 'created', 'status']

def now():
    return datetime.now().isoformat(timespec='seconds')

def required_input(label):
    while True:
        value = input(label).strip()
        if value:
            return value
        print('This field cannot be empty.')

class StorageManager:

    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def load(self, name):
        path = self.root / name
        if not path.exists():
            return []
        with path.open(encoding='utf-8', newline='') as file:
            return list(csv.DictReader(file))

    def save(self, name, fields, rows):
        path = self.root / name
        temp = path.with_suffix('.tmp')
        with temp.open('w', encoding='utf-8', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        temp.replace(path)

class Item:

    def __init__(self, id, category, color, location, description, owner, created=None, status='open'):
        self.id = str(id)
        self.category = category.strip().lower()
        self.color = color.strip().lower()
        self.location = location.strip().lower()
        self.description = description.strip()
        self.owner = owner
        self.created = created or now()
        self._status = status

    @property
    def status(self):
        return self._status

    def close(self):
        self._status = 'claimed'

    def to_dict(self):
        return {key: getattr(self, key) for key in FIELDS}

    def display(self):
        return f'{self.id} | {self.type} | {self.category} | {self.color} | {self.location} | {self.description} | {self.status} | {self.created}'

class LostItem(Item):
    type = 'lost'

class FoundItem(Item):
    type = 'found'

class MatchingEngine:
    threshold = 50

    @staticmethod
    def score(lost, found):
        if lost.category != found.category:
            return 0
        lost_words = set(lost.description.lower().split())
        found_words = set(found.description.lower().split())
        return 40 + 25 * (lost.color.strip() == found.color.strip()) + 20 * (lost.location.strip() == found.location.strip()) + (round(15 * len(lost_words & found_words) / len(lost_words | found_words)) if lost_words | found_words else 0)

    def rank(self, lost, items):
        results = [(self.score(lost, x), x) for x in items if isinstance(x, FoundItem) and x.status == 'open']
        return sorted([(s, x) for s, x in results if s >= self.threshold], key=lambda pair: pair[0], reverse=True)
USER_FIELDS = ['username', 'salt', 'digest']
CLAIM_FIELDS = ['id', 'lost_id', 'found_id', 'requester', 'status', 'created']

def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 200000).hex()

class TraceBack:

    def __init__(self, storage):
        self.storage = storage
        self.items = []
        for row in storage.load('items.csv'):
            row = dict(row)
            kind = row.pop('type')
            if kind not in ('lost', 'found'):
                raise ValueError('Invalid item type in CSV')
            self.items.append((LostItem if kind == 'lost' else FoundItem)(**row))
        self.users = storage.load('users.csv')
        self.claims = storage.load('claims.csv')
        self.engine = MatchingEngine()
        self.user = None

    def save_items(self):
        self.storage.save('items.csv', FIELDS, [x.to_dict() for x in self.items])

    def save_claims(self):
        self.storage.save('claims.csv', CLAIM_FIELDS, self.claims)

    def signup(self, username, password):
        username = username.strip().lower()
        if not username or len(password) < 8 or any((x['username'] == username for x in self.users)):
            raise ValueError('Use a unique username and password of at least 8 characters.')
        salt = secrets.token_hex(16)
        self.users.append(dict(username=username, salt=salt, digest=password_hash(password, salt)))
        self.storage.save('users.csv', USER_FIELDS, self.users)

    def login(self, username, password):
        username = username.strip().lower()
        index = 0

    while index < len(self.users):
        row = self.users[index]
        if row['username'] == username and hmac.compare_digest(
            row['digest'], password_hash(password, row['salt'])
        ):
            self.user = row['username']
            return True
        index += 1

    return False

    def require_user(self):
        if not self.user:
            raise ValueError('Please log in first.')

    def get_item(self, id):
        item = next((x for x in self.items if x.id == str(id)), None)
        if item is None:
            raise ValueError('Item ID not found.')
        return item

    def register(self, kind, category, color, location, description):
        self.require_user()
        if kind not in ('lost', 'found') or not all((x.strip() for x in (category, color, location, description))):
            raise ValueError('Invalid type or empty field.')
        cls = LostItem if kind == 'lost' else FoundItem
        counter = self.storage.root / 'next_id.txt'
        next_id = max(int(counter.read_text()) if counter.exists() else 1, max((int(x.id) for x in self.items), default=0) + 1)
        counter.write_text(str(next_id + 1))
        item = cls(next_id, category, color, location, description, self.user)
        self.items.append(item)
        self.save_items()
        return item

    def search(self, keyword='', kind='all', status='all'):
        return [x for x in self.items if (kind == 'all' or x.type == kind) and (status == 'all' or x.status == status) and (keyword.lower() in x.display().lower())]

    def owned_open(self, id):
        self.require_user()
        item = self.get_item(id)
        if item.owner != self.user or item.status != 'open':
            raise ValueError('Only your own open records can be changed.')
        if any((c['status'] == 'pending' and item.id in (c['lost_id'], c['found_id']) for c in self.claims)):
            raise ValueError('Resolve pending claims first.')
        return item

    def edit(self, id, category, color, location, description):
        item = self.owned_open(id)
        if not all((x.strip() for x in (category, color, location, description))):
            raise ValueError('Fields cannot be blank.')
        item.category, item.color, item.location = [x.strip().lower() for x in (category, color, location)]
        item.description = description.strip()
        self.save_items()

    def delete(self, id):
        item = self.owned_open(id)
        if any((item.id in (c['lost_id'], c['found_id']) for c in self.claims)):
            raise ValueError('Cannot delete a record with claim history.')
        self.items.remove(item)
        self.save_items()

    def matches(self, id):
        item = self.get_item(id)
        if not isinstance(item, LostItem) or item.status != 'open':
            raise ValueError('Choose an open lost item.')
        return self.engine.rank(item, self.items)

    def request_claim(self, lost_id, found_id):
        self.require_user()
        lost, found = (self.get_item(lost_id), self.get_item(found_id))
        if lost.owner != self.user or not isinstance(lost, LostItem) or (not isinstance(found, FoundItem)) or (lost.status != 'open') or (found.status != 'open') or (self.engine.score(lost, found) < 50):
            raise ValueError('Claim requires your open lost record and a qualifying open found record.')
        if any((c['lost_id'] == lost.id and c['found_id'] == found.id and (c['status'] == 'pending') for c in self.claims)):
            raise ValueError('Claim already pending.')
        claim = dict(id=str(max((int(c['id']) for c in self.claims), default=0) + 1), lost_id=lost.id, found_id=found.id, requester=self.user, status='pending', created=now())
        self.claims.append(claim)
        self.save_claims()
        return claim

    def resolve_claim(self, id, approve):
        self.require_user()
        c = next((c for c in self.claims if c['id'] == str(id) and c['status'] == 'pending'), None)
        if c is None:
            raise ValueError('Pending claim not found.')
        lost, found = (self.get_item(c['lost_id']), self.get_item(c['found_id']))
        if found.owner != self.user:
            raise ValueError('Only the finder can resolve this claim.')
        if approve:
            if lost.status != 'open' or found.status != 'open':
                raise ValueError('Item is no longer open.')
            lost.close()
            found.close()
            c['status'] = 'approved'
            for other in self.claims:
                if other is not c and other['status'] == 'pending' and (other['lost_id'] == lost.id or other['found_id'] == found.id):
                    other['status'] = 'rejected'
            self.save_items()
        else:
            c['status'] = 'rejected'
        self.save_claims()

    def dashboard(self):
        return {'type': Counter((x.type for x in self.items)), 'status': Counter((x.status for x in self.items)), 'category': Counter((x.category for x in self.items)), 'claims': Counter((c['status'] for c in self.claims))}

    def show_dashboard(self):
        for title, counts in self.dashboard().items():
            print('\n' + title.upper())
            for key, count in counts.items():
                print(f"{key:15} {'#' * min(count, 40)} {count}")

    def show_claims(self):
        for c in self.claims:
            if c['requester'] == self.user or self.get_item(c['found_id']).owner == self.user:
                print(c)

def details():
    return [required_input(label + ': ') for label in ('Category', 'Color', 'Location', 'Description')]

def main():
    try:
        app = TraceBack(StorageManager())
    except (OSError, ValueError, TypeError, KeyError, csv.Error) as error:
        print('Cannot load data:', error)
        return
    while True:
        try:
            if not app.user:
                choice = input('\nTRACEBACK | 1 Sign up | 2 Login | 0 Exit: ').strip()
                if choice == '0':
                    break
                if choice == '1':
                    app.signup(required_input('Username: '), getpass('Password: '))
                    print('Account created successfully. Please log in.')
                elif choice == '2':
                    print('Login successful.' if app.login(required_input('Username: '), getpass('Password: ')) else 'Incorrect username or password.')
                else:
                    print('Invalid choice.')
                continue
            print('\nTRACEBACK |', app.user)
            print('1 Register  2 View  3 Search  4 Match  5 Edit  6 Delete\n7 Request claim  8 View claims  9 Resolve claim  10 Dashboard  11 Logout  0 Exit')
            choice = input('Choice: ').strip()
            if choice == '0':
                break
            elif choice == '1':
                print('Registered:', app.register(required_input('lost/found: ').lower(), *details()).id)
            elif choice in ('2', '3'):
                rows = app.search() if choice == '2' else app.search(input('Keyword: '), input('Type (all/lost/found): ').strip().lower() or 'all', input('Status (all/open/claimed): ').strip().lower() or 'all')
                for x in rows:
                    print(x.display())
                if not rows:
                    print('No items found.')
            elif choice == '4':
                rows = app.matches(required_input('Lost ID: '))
                for score, item in rows:
                    print(f'{score}/100 | {item.display()}')
                if not rows:
                    print('No potential matches.')
                print('Verify ownership before returning an item.')
            elif choice == '5':
                app.edit(required_input('Item ID: '), *details())
                print('Item updated successfully.')
            elif choice == '6':
                id = required_input('Item ID: ')
                if input('Confirm delete (yes/no): ').lower() == 'yes':
                    app.delete(id)
                    print('Item deleted successfully.')
            elif choice == '7':
                print('Claim submitted:', app.request_claim(required_input('Lost ID: '), required_input('Found ID: '))['id'])
            elif choice == '8':
                app.show_claims()
            elif choice == '9':
                id = required_input('Claim ID: ')
                action = required_input('approve/reject: ').lower()
                if action not in ('approve', 'reject'):
                    raise ValueError('Invalid action.')
                if action == 'approve' and input('Ownership verified in person? (yes/no): ').lower() != 'yes':
                    continue
                app.resolve_claim(id, action == 'approve')
                print('Claim status updated.')
            elif choice == '10':
                app.show_dashboard()
            elif choice == '11':
                app.user = None
            else:
                print('Invalid choice.')
        except (ValueError, OSError, csv.Error) as error:
            print('Error:', error)
        except (EOFError, KeyboardInterrupt):
            print('\nExiting.')
            break
if __name__ == '__main__':
    main()
