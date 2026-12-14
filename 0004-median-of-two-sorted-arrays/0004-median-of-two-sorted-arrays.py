class Solution:
    def findMedianSortedArrays(self, nums1: list[int], nums2: list[int]) -> float:
        num3 = []
        num3 = nums1 + nums2
        num3.sort()
        lenth = len(num3)
        if lenth%2 != 0:
            mid = num3[(lenth//2)]
            return mid
        else:
            mid1 = num3[(lenth//2)] 
            mid2 = num3[(lenth//2) -1]
            return (mid1+mid2)/2