import pandas as pd
import numpy as np
from typing import List, Dict, Tuple
import sys

class ElectiveAllocationSystem:
    def __init__(self):
        self.students = []
        self.subjects = []
        self.pref_matrix = []
        self.cgpa = []
        self.subj_cap = {}
        
    def read_excel_data(self, file_path: str):
        try:
            df_s = pd.read_excel(file_path, sheet_name='Students')
            self.students = df_s['StudentID'].tolist()
            self.cgpa = df_s['CGPA'].tolist()
            df_subj = pd.read_excel(file_path, sheet_name='Subjects')
            self.subjects = df_subj['SubjectID'].tolist()
            for _, row in df_subj.iterrows():
                self.subj_cap[row['SubjectID']] = {
                    'min': row['MinCapacity'],
                    'max': row['MaxCapacity'],
                    'name': row['SubjectName']
                }
            df_p = pd.read_excel(file_path, sheet_name='Preferences')
            self.pref_matrix = []
            for _, row in df_p.iterrows():
                prefs = []
                for subj in self.subjects:
                    col = f"{subj}_Rank"
                    if col in df_p.columns:
                        prefs.append(int(row[col]))
                    else:
                        prefs.append(len(self.subjects))
                self.pref_matrix.append(prefs)
            print(f"Loaded: {len(self.students)} students, {len(self.subjects)} subjects")
        except Exception as e:
            print(f"Error reading Excel: {e}")
            sys.exit(1)

    def calc_happiness(self, rank: int, total: int) -> int:
        return total - rank + 1
    
    def create_priority_order(self) -> List[Tuple[int, int, float]]:
        priorities = []
        for i, _ in enumerate(self.students):
            for j, _ in enumerate(self.subjects):
                rank = self.pref_matrix[i][j]
                happiness = self.calc_happiness(rank, len(self.subjects))
                score = (self.cgpa[i] * 0.7) + (happiness * 0.3)
                priorities.append((i, j, score))
        priorities.sort(key=lambda x: x[2], reverse=True)
        return priorities
    
    def calc_total_happiness(self, allocation: Dict) -> int:
        total = 0
        for s_idx, subj_idx in allocation.items():
            rank = self.pref_matrix[s_idx][subj_idx]
            total += self.calc_happiness(rank, len(self.subjects))
        return total
    
    def get_student_happiness_in_subject(self, s_idx: int, subj_idx: int) -> int:
        """Calculate happiness for a specific student in a specific subject"""
        rank = self.pref_matrix[s_idx][subj_idx]
        return self.calc_happiness(rank, len(self.subjects))
    
    def find_reallocation_candidates(self, temp_alloc: Dict, subj_count: Dict) -> List[Tuple[int, int, int]]:
        """Find students that can be moved from over-capacity subjects to under-capacity subjects"""
        candidates = []
        
        # Find subjects that are over minimum capacity
        over_capacity_subjects = []
        for subj_idx, count in subj_count.items():
            subj_id = self.subjects[subj_idx]
            min_cap = self.subj_cap[subj_id]['min']
            if count > min_cap:
                over_capacity_subjects.append((subj_idx, count - min_cap))
        
        # Find subjects that are under minimum capacity
        under_capacity_subjects = []
        for subj_idx, count in subj_count.items():
            subj_id = self.subjects[subj_idx]
            min_cap = self.subj_cap[subj_id]['min']
            if count < min_cap:
                under_capacity_subjects.append((subj_idx, min_cap - count))
        
        # Find students in over-capacity subjects and their happiness in under-capacity subjects
        for s_idx, current_subj_idx in temp_alloc.items():
            if any(current_subj_idx == subj_idx for subj_idx, _ in over_capacity_subjects):
                current_happiness = self.get_student_happiness_in_subject(s_idx, current_subj_idx)
                
                for under_subj_idx, needed in under_capacity_subjects:
                    new_happiness = self.get_student_happiness_in_subject(s_idx, under_subj_idx)
                    # Store: (student_idx, from_subject, to_subject, happiness_change)
                    happiness_change = new_happiness - current_happiness
                    candidates.append((s_idx, current_subj_idx, under_subj_idx, happiness_change))
        
        return candidates
    
    def allocate_subjects(self) -> Dict:
        # Step 1: Initial allocation based on priority
        temp_alloc = {}
        subj_count = {j: 0 for j in range(len(self.subjects))}
        allocated = set()
        priorities = self.create_priority_order()
        
        # Initial allocation
        for s_idx, subj_idx, _ in priorities:
            if s_idx in allocated:
                continue
            subj_id = self.subjects[subj_idx]
            max_cap = self.subj_cap[subj_id]['max']
            if subj_count[subj_idx] < max_cap:
                temp_alloc[s_idx] = subj_idx
                subj_count[subj_idx] += 1
                allocated.add(s_idx)
        
        # Step 2: Calculate initial happiness
        initial_happiness = self.calc_total_happiness(temp_alloc)
        print(f"Initial allocation happiness: {initial_happiness}")
        
        # Step 3: Check minimum capacity constraints and reallocate if needed
        print("Checking minimum capacity constraints...")
        
        # Identify subjects not meeting minimum capacity
        subjects_needing_students = []
        for subj_idx, count in subj_count.items():
            subj_id = self.subjects[subj_idx]
            min_cap = self.subj_cap[subj_id]['min']
            if count < min_cap:
                subjects_needing_students.append((subj_idx, min_cap - count))
                print(f"Subject {self.subj_cap[subj_id]['name']} needs {min_cap - count} more students")
        
        # Step 4: Reallocate students to meet minimum capacity
        for subj_idx_needing, students_needed in subjects_needing_students:
            subj_id_needing = self.subjects[subj_idx_needing]
            
            # Find candidates for reallocation
            reallocation_candidates = self.find_reallocation_candidates(temp_alloc, subj_count)
            
            # Find candidates for this specific subject
            candidates_for_this_subject = [
                (s_idx, from_subj, to_subj, happiness_change) 
                for s_idx, from_subj, to_subj, happiness_change in reallocation_candidates
                if to_subj == subj_idx_needing
            ]
            
            # Sort by smallest happiness loss (or largest happiness gain)
            candidates_for_this_subject.sort(key=lambda x: x[3], reverse=True)
            
            # Reallocate students
            reallocated_count = 0
            for s_idx, from_subj, to_subj, happiness_change in candidates_for_this_subject:
                if reallocated_count >= students_needed:
                    break
                
                # Check if we can move this student
                from_subj_id = self.subjects[from_subj]
                from_min_cap = self.subj_cap[from_subj_id]['min']
                
                # Only move if the source subject will still meet minimum capacity
                if subj_count[from_subj] > from_min_cap:
                    # Check if target subject hasn't exceeded max capacity
                    to_subj_id = self.subjects[to_subj]
                    to_max_cap = self.subj_cap[to_subj_id]['max']
                    
                    if subj_count[to_subj] < to_max_cap:
                        # Perform the reallocation
                        temp_alloc[s_idx] = to_subj
                        subj_count[from_subj] -= 1
                        subj_count[to_subj] += 1
                        reallocated_count += 1
                        
                        print(f"Reallocated student {self.students[s_idx]} from {self.subj_cap[from_subj_id]['name']} to {self.subj_cap[to_subj_id]['name']} (happiness change: {happiness_change})")
        
        # Step 5: Handle remaining unallocated students
        unalloc = [i for i in range(len(self.students)) if i not in temp_alloc]
        
        # Try to fill remaining minimum capacity gaps with unallocated students
        for subj_idx, count in subj_count.items():
            subj_id = self.subjects[subj_idx]
            min_cap = self.subj_cap[subj_id]['min']
            max_cap = self.subj_cap[subj_id]['max']
            
            if count < min_cap and unalloc:
                needed = min(min_cap - count, len(unalloc), max_cap - count)
                for _ in range(needed):
                    if unalloc:
                        s_idx = unalloc.pop(0)
                        temp_alloc[s_idx] = subj_idx
                        subj_count[subj_idx] += 1
        
        # Step 6: Calculate final happiness
        final_happiness = self.calc_total_happiness(temp_alloc)
        print(f"Final allocation happiness: {final_happiness}")
        print(f"Happiness change: {final_happiness - initial_happiness}")
        
        return {'allocation': temp_alloc, 'subject_count': subj_count, 'unallocated': unalloc}

    def generate_report(self, result: Dict) -> str:
        r = []
        total_s = len(self.students)
        alloc_s = len(result['allocation'])
        unalloc_s = len(result['unallocated'])
        total_h = self.calc_total_happiness(result['allocation'])
        r.append(f"Total students: {total_s}")
        r.append(f"Allocated: {alloc_s}")
        r.append(f"Unallocated: {unalloc_s}")
        r.append(f"Total Happiness: {total_h}")
        if alloc_s > 0:
            r.append(f"Average Happiness: {total_h / alloc_s:.2f}")
        r.append("")
        r.append("Subject Allocation Summary:")
        
        # Check if minimum capacities are met
        min_capacity_issues = []
        for j, subj_id in enumerate(self.subjects):
            count = result['subject_count'][j]
            cap = self.subj_cap[subj_id]
            status = "✓" if count >= cap['min'] else "✗"
            r.append(f"{cap['name']}: {count} students ({cap['min']}-{cap['max']}) {status}")
            if count < cap['min']:
                min_capacity_issues.append(f"{cap['name']} is {cap['min'] - count} students short")
        
        if min_capacity_issues:
            r.append("")
            r.append("Minimum Capacity Issues:")
            for issue in min_capacity_issues:
                r.append(f"  - {issue}")
        
        r.append("")
        r.append("Student Allocations:")
        s_pairs = [(i, self.cgpa[i]) for i in range(len(self.students))]
        s_pairs.sort(key=lambda x: x[1], reverse=True)
        
        for s_idx, cgpa in s_pairs:
            s_id = self.students[s_idx]
            if s_idx in result['allocation']:
                subj_idx = result['allocation'][s_idx]
                subj_id = self.subjects[subj_idx]
                subj_name = self.subj_cap[subj_id]['name']
                rank = self.pref_matrix[s_idx][subj_idx]
                happiness = self.calc_happiness(rank, len(self.subjects))
                r.append(f"{s_id} (CGPA:{cgpa:.2f}) -> {subj_name} (Rank:{rank}, Happiness:{happiness})")
            else:
                r.append(f"{s_id} (CGPA:{cgpa:.2f}) -> UNALLOCATED")
        return "\n".join(r)

    def save_results(self, result: Dict, output: str):
        report = self.generate_report(result)
        try:
            with open(output, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"Results saved to: {output}")
        except Exception as e:
            print(f"Error saving: {e}")

def main():
    allocator = ElectiveAllocationSystem()
    excel_file = "student_data.xlsx"
    output_file = "allocation_results.txt"
    try:
        allocator.read_excel_data(excel_file)
        result = allocator.allocate_subjects()
        print("Generating report...")
        allocator.save_results(result, output_file)
        total_h = allocator.calc_total_happiness(result['allocation'])
        alloc_count = len(result['allocation'])
        print(f"Final Total Happiness: {total_h}")
        print(f"Average Happiness: {total_h/alloc_count:.2f}" if alloc_count > 0 else "No students allocated")
    except FileNotFoundError:
        print(f"Excel file '{excel_file}' not found.")
        print("Required sheets: Students, Subjects, Preferences")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()