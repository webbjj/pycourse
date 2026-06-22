class Question(object):
    def __init__(self,q,answer=None,options=None):
        self.q=q
        self.options=options
        self.answer=answer
        self.answerarg=None
        
        if options is not None:
            for i,opt in enumerate(options):
                if answer in opt:
                    self.answerarg=i
            
    def add_stats(self,average,std):
        self.average=average
        self.std=std
        
    def option_search(self,query):
        argmatch=None

        for i in range(0,len(self.options)):
            if query in self.options[i]:
                argmatch=i
        
        return argmatch
        
    def answer_search(self,query):
        argmatch=None
        for i in range(0,len(self.options)):
            if query in self.options[i]:
                argmatch=i

        return argmatch

    def score_search(self,query):
        score=0
        for i in range(0,len(self.options)):
            if query in self.options[i] and i==self.answerarg:
                score=1

        return score