def moveZeroes(nums):
        """
        :type nums: List[int]
        :rtype: None Do not return anything, modify nums in-place instead.
        """

        i = 0 
        j = 1
        print(len(nums))
        while j<len(nums) and i<j:
            if (nums[i]==0 and nums[j]!=0):
                temp = nums[i]
                nums[i] = nums[j]
                nums[j] = temp
                i = i + 1
            if i<len(nums) and nums[i]!=0:
                i = i + 1
            j = j + 1
        print(nums)   


moveZeroes([0,1,0,3,12])
moveZeroes([0,0])
moveZeroes([1,0])
moveZeroes([0,1])
moveZeroes([0])
moveZeroes([4,2,4,0,0,3,0,5,1,0])