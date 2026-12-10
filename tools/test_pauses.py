"""Pauses: finding them, and removing a stretch only where a hard cut already is (CPU only)."""
import unittest
import numpy as np
import wb_pauses as P

WORDS=[(1.,1.5,'Who'),(1.6,2.,'is'),(2.1,2.5,'it?'),(8.,8.6,'Me.')]

class Pauses(unittest.TestCase):
    def test_find(self):
        found=P.find(WORDS,12,[144])
        self.assertEqual([(p['start'],p['end']) for p in found],[(2.5,8.),(8.6,12)])
        self.assertEqual((found[0]['before'],found[0]['after'],found[0]['cuts']),('Who is it?','Me.',[6.]))
        self.assertEqual(found[1]['after'],'')
        self.assertEqual(len(P.find([],5,[])),1)

    def test_cuts(self):
        film=np.full((60,*P.SIZE[::-1]),40,np.uint8)
        film[30:]=120
        self.assertEqual(P.hard_cuts(film),[30])

    def test_plan(self):
        self.assertEqual(P.plan([(4,6)],[144],WORDS,288),[(96,144)])
        self.assertEqual(P.plan([(4,5.9)],[144],WORDS,288),[(96,144)])  # snaps to the cut
        for bad in ((3,4),(5,8.3),(2.,6.)):
            with self.assertRaises(ValueError):P.plan([bad],[144],WORDS,288)
        with self.assertRaises(ValueError):P.plan([(3.5,7)],[96,144],WORDS,288)

    def test_length(self):
        parts=P.kept([(96,144)],288)
        self.assertEqual(parts,[(0,96),(144,288)])
        sound=np.ones((288*2000,2),np.float32)
        self.assertEqual(len(P.join_audio(sound,parts)),240*2000)

if __name__=='__main__':unittest.main()
