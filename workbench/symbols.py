"""Lightweight public symbol indexes (keeps duplicate-address aliases)."""
from collections import defaultdict
class SymbolIndex:
    def __init__(self,publics):
        self.publics=list(publics)
        self.by_name=defaultdict(list);self.by_location=defaultdict(list)
        for p in self.publics:
            self.by_name[p.name].append(p)
            self.by_location[(p.segment,p.offset)].append(p)

    def find(self,name):return list(self.by_name.get(name,()))

    def at(self,segment,offset):return list(self.by_location.get((segment,offset),()))

    def aliases(self,p):return self.at(p.segment,p.offset)

    def stats(self):return {'public_records':len(self.publics),'unique_locations':len(self.by_location),
                            'unique_names':len(self.by_name)}
