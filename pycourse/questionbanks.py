import numpy as np
import matplotlib.pyplot as plt
import re
import copy

class QuestionBank(object):
    def __init__(self,questions=None,question_ids=None):
        """Define a question bank

        Parameters
        ----------
        questions : str
            Questions in the question banks
        question_ids : str
            Question IDs or Names if given
        """

        
        self.questions=np.array([])
        self.qids=np.array([])
        self.f_indices=np.array([])
        self.f_stds=np.array([])
        self.d_indices=np.array([])
        self.d_effs=np.array([])
     
        if questions is not None:
            self.questions=questions


        if question_ids is not None:
            self.qids=question_ids
        elif len(self.questions)>0:
            self.qids=np.linspace(0,len(self.questions),len(self.questions)+1)


    def add_questions(self,questions,question_ids=None):
        """Add questions to the question bank

        Parameters
        ----------
        questions : str
            Questions in the question banks
        question_ids : str
            Question IDs or Names if given
        """
        
        self.questions=np.append(self.questions,questions)

        if question_ids is None:
            nq=len(self.questions)
            nid=len(self.qids)

            self.qids=np.append(self.qids,np.linspace(nid,nq+nid,nq-nid+1))
        else:
            self.qids=np.append(self.qids,question_ids)

    def add_f_indices(self,f_indices,f_stds):
        """Add facility indices and standard deviations

        Parameters
        ----------
        f_indices : float
            Facility Indices, which measure how difficult a question is
        f_stds : float
            Standard deviations, showing the spread in students that submitted the correct answers
        """
        self.f_indices=np.append(self.f_indices,f_indices)
        self.f_stds=np.append(self.f_stds,f_stds)       

    def add_d_indices(self,d_indices,d_effs):
        """Add facility indices and standard deviations

        Parameters
        ----------
        d_indices : float
            Discrimination index, which measures how well a question discriminates between high and low 
            performing students
        d_indices : float
            Discrimination efficiency, which measures how well a question discriminates between high and low 
            performing students, accounting for question difficulty
        """
        self.d_indices=np.append(self.d_indices,d_indices)
        self.d_effs=np.append(self.d_effs,d_effs)  