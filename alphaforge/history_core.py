"""Reversible document history, independent of Qt."""
from copy import deepcopy
import pickle


def changes(a,b,path=()):
    if a==b:
        return
    if isinstance(a,dict) and isinstance(b,dict):
        for k in a.keys()|b.keys():
            if k not in a or k not in b:
                yield (path+(k,), 'key', (k in a,a.get(k)),(k in b,b.get(k)))
            else:
                yield from changes(a[k],b[k],path+(k,))
    elif isinstance(a,list) and isinstance(b,list):
        i=0
        while i<min(len(a),len(b)) and a[i]==b[i]:
            i+=1
        yield (path,'tail',(i,a[i:]),(i,b[i:]))
    else:
        yield (path,'key',(True,a),(True,b))

class History:
    def __init__(self,limit=2000,budget=256*1024*1024):
        self.limit=limit
        self.budget=budget
        self.past=[]
        self.future=[]
        self.current=None
        self.used=0
    def record(self,state):
        if self.current is None:
            self.current=deepcopy(state)
            return
        delta=list(changes(self.current,state))
        if not delta:
            return
        blob=pickle.dumps(delta,protocol=4)
        self.used-=sum(map(len,self.future))
        self.future.clear()
        self.past.append(blob)
        self.used+=len(blob)
        self.trim()
        self.current=deepcopy(state)
    def configure(self, limit: int, budget: int) -> None:
        """Apply limits without changing the current document state."""
        self.limit = limit
        self.budget = budget
        self.trim()

    def trim(self) -> None:
        """Discard distant entries while preserving contiguous undo/redo chains."""
        while len(self.past) + len(self.future) > self.limit or self.used > self.budget:
            entries = self.past if self.past else self.future
            if not entries:
                break
            self.used -= len(entries.pop(0))

    def step(self,redo=False):
        src,dst=(self.future,self.past) if redo else (self.past,self.future)
        if not src:
            return None
        blob=src.pop()
        dst.append(blob)
        for path,kind,old,new in pickle.loads(blob):
            value=new if redo else old
            obj=self.current
            for k in path[:-1]:
                obj=obj[k]
            if kind=='tail':
                target=obj[path[-1]]
                i,tail=value
                target[i:]=tail
            elif value[0]:
                obj[path[-1]]=value[1]
            else:
                obj.pop(path[-1],None)
        return deepcopy(self.current)

