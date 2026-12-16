package badfixture.frame.shop.repository;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

import com.interxlab.frame.sample.entity.Category;

public interface BulkRepository extends JpaRepository<Category, Long> {

    @Modifying
    @Query("update Category c set c.name = 'x'")
    int renameAll();
}
